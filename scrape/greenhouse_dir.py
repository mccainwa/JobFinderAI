from __future__ import annotations

from typing import List, Dict, Any

import asyncio
import httpx

from bs4 import BeautifulSoup

from .search_utils import ddg_search
from .greenhouse import extract_job_detail as gh_extract

SOURCE = "greenhouse"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; JobHarvester/1.0)"}


def _build_query(prefs: Dict[str, Any]) -> str:
    roles = prefs.get("roles") or []
    req = prefs.get("keywords_required") or []
    nice = prefs.get("keywords_nice") or []
    role_part = " OR ".join([f'"{r}"' for r in roles]) or "data scientist"
    kw_part = " ".join(req[:3] + nice[:2])
    return f"site:boards.greenhouse.io ({role_part}) {kw_part}"


async def fetch_jobs(prefs: Dict[str, Any], max_results: int = 40) -> List[Dict[str, Any]]:
    query = _build_query(prefs)
    links = await ddg_search(query, max_results=max_results)
    out: List[Dict[str, Any]] = []
    timeout = httpx.Timeout(20.0)
    async with httpx.AsyncClient(timeout=timeout, headers={"User-Agent": "personal-ats/0.1"}) as client:
        for url in links:
            if "/jobs/" not in url:
                continue
            try:
                resp = await client.get(url)
                if resp.status_code != 200:
                    continue
                detail = gh_extract(resp.text)
                title = detail.get("title") or ""
                company = detail.get("company") or ""
                if not title:
                    # try from page
                    soup = BeautifulSoup(resp.text, "lxml")
                    title = (soup.select_one("h1") or soup.title or {}).get_text(strip=True)
                out.append({
                    "title": title,
                    "company": company,
                    "url": url,
                    "location": detail.get("location"),
                    "jd_text": detail.get("jd_text", ""),
                    "source": SOURCE,
                })
            except Exception:
                continue
    return out


async def harvest_greenhouse_board(board_url: str) -> List[Dict[str, Any]]:
    jobs: List[Dict[str, Any]] = []
    async with httpx.AsyncClient(follow_redirects=True, headers=HEADERS, timeout=30) as client:
        try:
            r = await client.get(board_url)
            if r.status_code >= 400:
                return jobs
            soup = BeautifulSoup(r.text, "lxml")
            company = (
                (soup.select_one("meta[property='og:site_name']") or {}).get("content")
                or (soup.title.get_text(strip=True) if soup.title else "")
            )
            for a in soup.select("a.opening, .opening a, a[href*='/jobs/']"):
                href = a.get("href") or ""
                title = a.get_text(strip=True)
                if not href or not title:
                    continue
                if href.startswith("/"):
                    job_url = board_url.rstrip("/") + href
                elif href.startswith("http"):
                    job_url = href
                else:
                    job_url = f"{board_url.rstrip('/')}/{href}"

                jr = await client.get(job_url)
                if jr.status_code >= 400:
                    continue
                jsoup = BeautifulSoup(jr.text, "lxml")
                loc = ""
                loc_el = jsoup.select_one(".location") or jsoup.find(string=lambda s: s and "Location" in s)
                if loc_el:
                    loc = loc_el.get_text(strip=True) if hasattr(loc_el, "get_text") else str(loc_el).strip()
                desc_el = jsoup.select_one("div#content") or jsoup.select_one(".content")
                desc = (
                    " ".join(desc_el.get_text(" ", strip=True).split()) if desc_el else " ".join(jsoup.get_text(" ", strip=True).split())
                )
                jobs.append(
                    {
                        "title": title,
                        "company": company or "",
                        "location": loc,
                        "jd_text": desc,
                        "url": job_url,
                        "source": SOURCE,
                    }
                )
                await asyncio.sleep(0.2)
        except Exception:
            return jobs
    return jobs
