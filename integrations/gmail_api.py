from __future__ import annotations

import os
import asyncio
import re
import base64
import datetime as dt
from typing import List, Dict, Tuple
import time
import json
import logging
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import httpx
from bs4 import BeautifulSoup
from contextlib import asynccontextmanager
from urllib.parse import urlparse, urljoin


CREDS_DIR = Path("data/creds")
STATE_DIR = Path("data/state")
CREDS_DIR.mkdir(parents=True, exist_ok=True)
STATE_DIR.mkdir(parents=True, exist_ok=True)
CLIENT_SECRET_PATH = CREDS_DIR / "client_secret.json"
TOKEN_PATH = STATE_DIR / "token.json"

# Read-only scope
SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
GMAIL_CACHE_PATH = STATE_DIR / "gmail_cache.json"
GMAIL_CACHE_MIN = int(os.environ.get("GMAIL_CACHE_MINUTES", "0") or 0)

ATS_HOSTS = [
    "boards.greenhouse.io",
    "jobs.lever.co",
    "jobs.ashbyhq.com",
    "apply.workable.com",
    "smartrecruiters.com",
    "myworkdayjobs.com",
    "workdayjobs.com",
    "icims.com",
    "bamboohr.com",
    "recruitee.com",
    "jobvite.com",
    "careers.microsoft.com",
]
ATS_HOSTS_LOWER = tuple(h.lower() for h in ATS_HOSTS)
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) PersonalATS/1.1"
COMMON_HEADERS = {"User-Agent": UA, "Accept": "text/html,application/xhtml+xml", "Accept-Language": "en-US,en;q=0.8"}

# Regex-based ATS matcher
ATS_HOST_PATTERNS = [
    r"(?:^|\.)boards\.greenhouse\.io$",
    r"(?:^|\.)jobs\.lever\.co$",
    r"(?:^|\.)jobs\.ashbyhq\.com$",
    r"(?:^|\.)apply\.workable\.com$",
    r"(?:^|\.)smartrecruiters\.com$",
    r"(?:^|\.)icims\.com$",
    r"(?:^|\.)bamboohr\.com$",
    r"(?:^|\.)recruitee\.com$",
    r"(?:^|\.)jobvite\.com$",
    r"(?:^|\.)workdayjobs\.com$",
    r"(?:^|\.)myworkdayjobs\.com$",
    r"(?:^|\.)wd\d+\.myworkdayjobs\.com$",
    r"(?:^|\.)successfactors\.com$",
    r"(?:^|\.)oraclecloud\.com$",
    r"(?:^|\.)taleo\.net$",
    r"(?:^|\.)eightfold\.ai$",
]
ATS_HOST_REGEXES = [re.compile(p, re.I) for p in ATS_HOST_PATTERNS]

def is_ats_host(host: str) -> bool:
    host = (host or "").lower()
    return any(rx.search(host) for rx in ATS_HOST_REGEXES) or host.endswith(ATS_HOSTS_LOWER)


def _get_service():
    creds = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CLIENT_SECRET_PATH.exists():
                raise FileNotFoundError(
                    f"Missing {CLIENT_SECRET_PATH}. Place your Google OAuth Desktop client JSON at this path."
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET_PATH), SCOPES)
            try:
                creds = flow.run_local_server(port=0, prompt="consent")
            except Exception as e:
                msg = str(e)
                if "access_denied" in msg or "Error 403" in msg:
                    raise RuntimeError(
                        "Google OAuth access denied. Add your Google account to the OAuth consent screen Test users, "
                        "ensure Gmail API is enabled, then delete data/state/token.json and try again."
                    ) from e
                raise
        TOKEN_PATH.write_text(creds.to_json())
    return build("gmail", "v1", credentials=creds, cache_discovery=False)


def _execute_with_backoff(req, tries: int = 5, base_delay: float = 1.0):
    last_err = None
    for i in range(tries):
        try:
            return req.execute()
        except HttpError as e:
            status = getattr(e, "resp", None) and getattr(e.resp, "status", None)
            if status in (429, 500, 502, 503, 504):
                time.sleep(base_delay * (2 ** i))
                last_err = e
                continue
            raise
        except Exception as e:
            # Treat as transient up to a couple times
            if i < tries - 1:
                time.sleep(base_delay * (2 ** i))
                last_err = e
                continue
            raise
    if last_err:
        raise last_err
    raise RuntimeError("_execute_with_backoff exhausted without result")


def _make_query(from_filters: List[str], subject_filters: List[str], days_back: int) -> str:
    after_date = (dt.date.today() - dt.timedelta(days=days_back)).strftime("%Y/%m/%d")
    parts = [f"after:{after_date}"]
    if from_filters:
        parts.append("(" + " OR ".join(f"from:{f}" for f in from_filters) + ")")
    if subject_filters:
        parts.append("(" + " OR ".join(f"subject:\"{s}\"" for s in subject_filters) + ")")
    return " ".join(parts)


def _get_message_ids(service, q, max_results=200) -> List[str]:
    # Optional cache by query string
    if GMAIL_CACHE_MIN > 0:
        try:
            if GMAIL_CACHE_PATH.exists():
                data = json.loads(GMAIL_CACHE_PATH.read_text(encoding="utf-8"))
                rec = data.get(q)
                if rec and (time.time() - float(rec.get("ts", 0))) < GMAIL_CACHE_MIN * 60:
                    ids = rec.get("ids", [])
                    return ids[:max_results]
        except Exception:
            pass

    msgs: List[str] = []
    req = service.users().messages().list(userId="me", q=q, maxResults=100)
    while req is not None and len(msgs) < max_results:
        res = _execute_with_backoff(req)
        for m in res.get("messages", []) or []:
            msgs.append(m["id"])
        req = service.users().messages().list_next(previous_request=req, previous_response=res)
    # Write cache
    if GMAIL_CACHE_MIN > 0:
        try:
            data = {}
            if GMAIL_CACHE_PATH.exists():
                data = json.loads(GMAIL_CACHE_PATH.read_text(encoding="utf-8"))
            data[q] = {"ids": msgs[:max_results], "ts": time.time()}
            GMAIL_CACHE_PATH.write_text(json.dumps(data), encoding="utf-8")
        except Exception:
            pass
    return msgs[:max_results]


def _get_message_full(service, msg_id: str) -> Tuple[str, str]:
    req = service.users().messages().get(userId="me", id=msg_id, format="full")
    msg = _execute_with_backoff(req)
    payload = msg.get("payload", {})
    headers = payload.get("headers", []) or []
    sender = ""
    for h in headers:
        if (h.get("name") or "").lower() == "from":
            sender = h.get("value") or ""
            break

    def walk(p):
        if p.get("mimeType") == "text/html" and p.get("body", {}).get("data"):
            return base64.urlsafe_b64decode(p["body"]["data"]).decode("utf-8", errors="ignore")
        for sub in p.get("parts", []) or []:
            html = walk(sub)
            if html:
                return html
        return ""

    html = walk(payload)
    return (html or "", sender)


def extract_ats_links_from_html(html: str) -> List[str]:
    if not html:
        return []
    # naive link scan
    raw = re.findall(r"https?://[^\s\"'>]+", html)
    keep = []
    for u in raw:
        if any(host in u for host in ATS_HOSTS):
            # strip tracking params
            u = re.sub(r"[?&](utm_[^&=]+|trk|si|ocid)=[^&]*", "", u)
            keep.append(u.rstrip(').,;'))
    seen, out = set(), []
    for u in keep:
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out


def _extract_all_links(html: str) -> List[str]:
    if not html:
        return []
    soup = BeautifulSoup(html, "lxml")
    links: List[str] = []
    for a in soup.find_all("a", href=True):
        href = (a.get("href") or "").strip()
        if href.startswith("http"):
            links.append(href)
    seen, out = set(), []
    for u in links:
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out


async def _resolve_one(client: httpx.AsyncClient, url: str) -> str | None:
    try:
        r = await client.head(url, follow_redirects=True, timeout=15)
        final = str(r.url)
        host = (r.url.host or "").lower()
        if host.endswith(ATS_HOSTS_LOWER):
            return final
        r = await client.get(url, follow_redirects=True, timeout=20)
        final = str(r.url)
        host = (r.url.host or "").lower()
        if host.endswith(ATS_HOSTS_LOWER):
            return final
    except Exception:
        return None
    return None


async def _resolve_redirects_to_ats(urls: List[str], limit: int = 400) -> List[str]:
    async with httpx.AsyncClient(headers=COMMON_HEADERS) as client:
        tasks = [_resolve_one(client, u) for u in urls[:limit]]
        results = await asyncio.gather(*tasks, return_exceptions=True)
    seen = set()
    out: List[str] = []
    for final in results:
        if isinstance(final, str) and final and final not in seen:
            seen.add(final)
            out.append(final)
    return out


# -------- One-hop: recover ATS from LinkedIn/Indeed landings --------

def _host(url: str) -> str:
    from urllib.parse import urlparse
    try:
        return (urlparse(url).hostname or "").lower()
    except Exception:
        return ""


async def _resolve_final(client: httpx.AsyncClient, url: str) -> str | None:
    try:
        r = await client.get(url, follow_redirects=True, timeout=20, headers={"User-Agent": UA, "Accept": "text/html"})
        return str(r.url)
    except Exception:
        return None


async def _extract_external_apply_from_li_indeed(client: httpx.AsyncClient, url: str) -> str | None:
    try:
        r = await client.get(url, follow_redirects=True, timeout=25, headers={"User-Agent": UA})
        soup = BeautifulSoup(r.text, "lxml")
    except Exception:
        return None
    hrefs: List[str] = []
    for a in soup.find_all("a", href=True):
        text = (a.get_text(" ", strip=True) or "").lower()
        if "apply" in text or "company site" in text or "external" in text or "apply on company" in text:
            hrefs.append(a["href"])
    hrefs += [a["href"] for a in soup.find_all("a", href=True)]
    async with httpx.AsyncClient(headers=COMMON_HEADERS) as tmp:
        for h in hrefs:
            if not h.startswith("http"):
                continue
            try:
                r2 = await tmp.get(h, follow_redirects=True, timeout=15)
                final = str(r2.url)
                if is_ats_host(_host(final)):
                    return final
            except Exception:
                continue
    # Playwright fallback for tough pages (no login, public only)
    try:
        got = await _pw_offsite_apply_to_ats(url)
        if got and is_ats_host(_host(got)):
            return got
    except Exception:
        pass
    return None


async def _resolve_and_keep_ats(urls: List[str], limit: int = 300) -> tuple[List[str], List[str]]:
    ats_final: List[str] = []
    li_indeed: List[str] = []
    async with httpx.AsyncClient(headers=COMMON_HEADERS) as client:
        finals = await asyncio.gather(*[_resolve_final(client, u) for u in urls[:limit]], return_exceptions=True)
    for f in finals:
        if not isinstance(f, str) or not f:
            continue
        h = _host(f)
        if h.endswith(ATS_HOSTS_LOWER):
            ats_final.append(f)
        elif "linkedin.com" in h or "indeed.com" in h:
            li_indeed.append(f)
    # Dedup preserve order
    def dedup(xs: List[str]) -> List[str]:
        seen = set(); out: List[str] = []
        for x in xs:
            if x not in seen:
                seen.add(x); out.append(x)
        return out
    return dedup(ats_final), dedup(li_indeed)


async def _one_hop_from_li_indeed_to_ats(li_indeed_urls: List[str], limit: int = 60) -> List[str]:
    async with httpx.AsyncClient(headers=COMMON_HEADERS) as client:
        hops = await asyncio.gather(*[_extract_external_apply_from_li_indeed(client, u) for u in li_indeed_urls[:limit]], return_exceptions=True)
    seen = set(); out: List[str] = []
    for u in hops:
        if isinstance(u, str) and u and u not in seen:
            seen.add(u); out.append(u)
    return out


def list_job_alert_links(from_filters: List[str], subject_filters: List[str], days_back: int = 30, max_messages: int = 200) -> List[str]:
    service = _get_service()
    q = _make_query(from_filters, subject_filters, days_back)
    print("[gmail_api] Gmail query:", q)
    ids = _get_message_ids(service, q, max_results=max_messages)
    print("[gmail_api] Matched messages:", len(ids))

    raw_links: List[str] = []
    for mid in ids:
        html, _ = _get_message_full(service, mid)
        raw_links.extend(_extract_all_links(html))
    print("[gmail_api] Raw links found:", len(raw_links))

    # Resolve direct finals synchronously (avoid event loop issues in Streamlit thread)
    ats_direct: List[str] = []
    li_indeed: List[str] = []
    sess = httpx.Client(headers=COMMON_HEADERS, follow_redirects=True, timeout=15)
    seen_final = set()
    for u in raw_links[:400]:
        try:
            r = sess.get(u)
            final = str(r.url)
            h = (r.url.host or "").lower()
            if is_ats_host(h):
                if final not in seen_final:
                    seen_final.add(final)
                    ats_direct.append(final)
            elif "linkedin.com" in h or "indeed.com" in h:
                li_indeed.append(final)
        except Exception:
            continue
    print("[gmail_api] Direct ATS links:", len(ats_direct))
    print("[gmail_api] LI/Indeed landings:", len(li_indeed))

    # One-hop synchronously: scan LI/Indeed pages and follow external anchors
    extra_ats: List[str] = []
    for url in li_indeed[:60]:
        try:
            r = sess.get(url)
            soup = BeautifulSoup(r.text, "lxml")
            hrefs = [a.get("href") for a in soup.find_all("a", href=True)]

            # If this is a search/listing page (not a job detail), try to pick job detail links
            host = _host(url)
            path = urlparse(url).path.lower()
            candidates = []
            if "linkedin.com" in host and ("/jobs/search" in path or "search-results" in path):
                # LinkedIn job detail pattern: /jobs/view/<id>
                for a in soup.find_all("a", href=True):
                    h = a.get("href")
                    if h and "/jobs/view/" in h:
                        candidates.append(urljoin(url, h))
            if "indeed.com" in host and "/jobs" in path and "/viewjob" not in path:
                for a in soup.find_all("a", href=True):
                    h = a.get("href")
                    if not h:
                        continue
                    if "/viewjob" in h or "vjk=" in h:
                        candidates.append(urljoin(url, h))
            # Add all anchors as fallbacks
            for h in hrefs:
                if h and h.startswith("http"):
                    candidates.append(h)

            # Dedup while preserving order and cap per page
            seen_local = set()
            pruned = []
            for c in candidates:
                if c not in seen_local:
                    seen_local.add(c)
                    pruned.append(c)
                if len(pruned) >= 20:
                    break

            for h in pruned:
                if not h or not h.startswith("http"):
                    continue
                try:
                    r2 = sess.get(h)
                    final = str(r2.url)
                    if is_ats_host((r2.url.host or "").lower()):
                        extra_ats.append(final)
                        break
                except Exception:
                    continue
        except Exception:
            continue
    # Dedup recovered
    seen = set(); extra_ats = [u for u in extra_ats if not (u in seen or seen.add(u))]
    print("[gmail_api] Recovered ATS from LI/Indeed:", len(extra_ats))

    seen = set(); out: List[str] = []
    for u in ats_direct + extra_ats:
        if u not in seen:
            seen.add(u); out.append(u)
    print("[gmail_api] Total ATS links:", len(out))
    sess.close()
    return out


# -------- Optional Playwright-powered extractor (fallback for tough pages) --------
@asynccontextmanager
async def _playwright_context(storage_state=None):
    try:
        from playwright.async_api import async_playwright
    except Exception:
        # Playwright not available
        yield None
        return
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(user_agent=UA, storage_state=storage_state)
        try:
            yield context
        finally:
            await context.close()
            await browser.close()


async def _pw_offsite_apply_to_ats(start_url: str, max_wait: float = 15000) -> str | None:
    """Open LinkedIn/Indeed job page and capture offsite Apply URL to ATS."""
    try:
        from playwright.async_api import TimeoutError as PWTimeout
    except Exception:
        return None
    async with _playwright_context() as ctx:
        if ctx is None:
            return None
        page = await ctx.new_page()

        target_url = {"val": None}

        def _maybe_capture(url: str):
            try:
                host = (urlparse(url).hostname or "").lower()
                if is_ats_host(host):
                    target_url["val"] = url
                    return True
            except Exception:
                pass
            return False

        async def on_request(req):
            _maybe_capture(req.url)

        page.on("request", on_request)
        popup_future = asyncio.create_task(page.wait_for_event("popup", timeout=max_wait))

        try:
            await page.goto(start_url, wait_until="domcontentloaded", timeout=max_wait)
        except Exception:
            return None

        textual = [
            "a:has-text('Apply on company site')",
            "button:has-text('Apply on company site')",
            "a:has-text('Apply externally')",
            "button:has-text('Apply externally')",
            "a:has-text('Apply')",
            "button:has-text('Apply')",
            "a:has-text('Company site')",
            "button:has-text('Company site')",
        ]

        async def try_click(selector: str) -> str | None:
            try:
                el = await page.wait_for_selector(selector, timeout=4000)
                if not el:
                    return None
                href = await el.get_attribute("href")
                if href and _maybe_capture(href):
                    return href
                await el.click(timeout=4000)
                try:
                    await page.wait_for_load_state("domcontentloaded", timeout=6000)
                except PWTimeout:
                    pass
                if _maybe_capture(page.url):
                    return page.url
                if target_url["val"]:
                    return target_url["val"]
                try:
                    pop = await popup_future
                except Exception:
                    pop = None
                if pop:
                    try:
                        await pop.wait_for_load_state("domcontentloaded", timeout=6000)
                        if _maybe_capture(pop.url):
                            return pop.url
                        anchors = await pop.locator("a[href]").all()
                        for a in anchors:
                            h = await a.get_attribute("href")
                            if h and _maybe_capture(h):
                                return h
                    except Exception:
                        pass
                return None
            except PWTimeout:
                return None
            except Exception:
                return None

        for sel in textual:
            got = await try_click(sel)
            if got:
                return got

        span_selectors = [
            "span.jobsearch-IndeedApplyButton-newDesign",
            "span.artdeco-button__text",
            "span:has-text('Apply')",
        ]

        async def click_parent_clickable(span_sel: str) -> str | None:
            try:
                span = await page.wait_for_selector(span_sel, timeout=4000)
                if not span:
                    return None
                clickable = await span.evaluate_handle(
                    """
                    (node) => {
                      function closest(el, sel) {
                        while (el && el.nodeType === 1) {
                          if (el.matches(sel)) return el;
                          el = el.parentElement;
                        }
                        return null;
                      }
                      return closest(node, 'a,button');
                    }
                    """
                )
                if not clickable:
                    return None
                try:
                    tag = await (await clickable.get_property("tagName")).json_value()
                    tag = (tag or "").lower()
                except Exception:
                    tag = ""
                if tag == "a":
                    try:
                        href = await clickable.get_attribute("href")
                        if href and _maybe_capture(href):
                            return href
                    except Exception:
                        pass
                try:
                    await clickable.as_element().click(timeout=4000)
                except Exception:
                    try:
                        await span.click(timeout=4000)
                    except Exception:
                        return None
                try:
                    await page.wait_for_load_state("domcontentloaded", timeout=6000)
                except PWTimeout:
                    pass
                if _maybe_capture(page.url):
                    return page.url
                if target_url["val"]:
                    return target_url["val"]
                try:
                    pop = await popup_future
                except Exception:
                    pop = None
                if pop:
                    try:
                        await pop.wait_for_load_state("domcontentloaded", timeout=6000)
                        if _maybe_capture(pop.url):
                            return pop.url
                        anchors = await pop.locator("a[href]").all()
                        for a in anchors:
                            h = await a.get_attribute("href")
                            if h and _maybe_capture(h):
                                return h
                    except Exception:
                        pass
                anchors = await page.locator("a[href]").all()
                for a in anchors:
                    try:
                        href = await a.get_attribute("href")
                        if href and _maybe_capture(href):
                            return href
                    except Exception:
                        continue
                return None
            except PWTimeout:
                return None
            except Exception:
                return None

        for s in span_selectors:
            got = await click_parent_clickable(s)
            if got:
                return got

        anchors = await page.locator("a[href]").all()
        for a in anchors:
            try:
                href = await a.get_attribute("href")
                if not href:
                    continue
                if is_ats_host((urlparse(href).hostname or "").lower()):
                    return href
            except Exception:
                continue
        return None


def _extract_sender_email(raw_from: str) -> str:
    if not raw_from:
        return ""
    m = re.search(r"([A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,})", raw_from, re.I)
    return (m.group(1) if m else raw_from).strip().lower()


def list_job_alert_links_by_sender(
    from_filters: List[str], subject_filters: List[str], days_back: int = 7, max_results: int = 200
) -> Dict[str, List[str]]:
    service = _get_service()
    q = _make_query(from_filters, subject_filters, days_back)
    ids = _get_message_ids(service, q, max_results=max_results)
    by_sender: Dict[str, List[str]] = {}
    for mid in ids:
        html, raw_from = _get_message_full(service, mid)
        sender = _extract_sender_email(raw_from)
        links = extract_ats_links_from_html(html)
        if not links:
            continue
        bucket = by_sender.setdefault(sender or "unknown", [])
        bucket.extend(links)
    # Dedup links per sender while preserving order
    for s, lst in list(by_sender.items()):
        seen = set()
        uniq = []
        for u in lst:
            if u not in seen:
                seen.add(u)
                uniq.append(u)
        by_sender[s] = uniq
    return by_sender
