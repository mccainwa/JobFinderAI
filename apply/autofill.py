from __future__ import annotations

import asyncio
import os
import urllib.parse
from typing import Dict, List, Any, Tuple, Optional, Callable
import logging

from playwright.async_api import async_playwright
import httpx
from core.utils import read_resume_text
from core.database import get_session
from core.models import Job as JobModel
from generate.answers import answer_question
from .login import login_or_register


SITE_MODULES = {
    "boards.greenhouse.io": "apply.sites.greenhouse",
    "jobs.lever.co": "apply.sites.lever",
    "jobs.ashbyhq.com": "apply.sites.ashby",
    "apply.workable.com": "apply.sites.workable",
    # Additional ATS hosts mapped to generic filler or specific wrappers
    "myworkdayjobs.com": "apply.sites.workday",
    "workdayjobs.com": "apply.sites.workday",
    "smartrecruiters.com": "apply.sites.smartrecruiters",
    "icims.com": "apply.sites.icims",
    "bamboohr.com": "apply.sites.bamboohr",
    "recruitee.com": "apply.sites.recruitee",
    "jobvite.com": "apply.sites.jobvite",
    "successfactors.com": "apply.sites.successfactors",
    "oraclecloud.com": "apply.sites.oraclecloud",
    "taleo.net": "apply.sites.taleo",
    "eightfold.ai": "apply.sites.eightfold",
    "boostie.jobs": "apply.sites.boostie",
    "lp.boostie.jobs": "apply.sites.boostie",
}


def is_whitelisted(url: str, whitelist: List[str]) -> bool:
    try:
        host = urllib.parse.urlparse(url).netloc.lower()
        return any(host.endswith(d.lower()) for d in whitelist)
    except Exception:
        return False


# Known ATS suffixes used to recognize destinations
ATS_SUFFIXES = tuple(
    s.lower()
    for s in [
        "boards.greenhouse.io",
        "jobs.lever.co",
        "jobs.ashbyhq.com",
        "apply.workable.com",
        "myworkdayjobs.com",
        "workdayjobs.com",
        "smartrecruiters.com",
        "icims.com",
        "bamboohr.com",
        "recruitee.com",
        "jobvite.com",
        "successfactors.com",
        "oraclecloud.com",
        "taleo.net",
        "eightfold.ai",
    ]
)


def _host(url: str) -> str:
    try:
        return (urllib.parse.urlparse(url).hostname or "").lower()
    except Exception:
        return ""


def _is_ats_host(host: str) -> bool:
    host = (host or "").lower()
    return any(host.endswith(sfx) for sfx in ATS_SUFFIXES)


async def _httpx_follow(url: str) -> Optional[str]:
    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=15) as client:
            r = await client.get(url, headers={"User-Agent": "Mozilla/5.0 PersonalATS/1.1"})
            return str(r.url)
    except Exception:
        return None


async def _pw_find_offsite_ats(start_url: str, whitelist: List[str]) -> Optional[str]:
    """Open a page and try to capture a link or redirect to a whitelisted ATS."""
    try:
        from playwright.async_api import TimeoutError as PWTimeout
    except Exception:
        return None
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()
        try:
            await page.goto(start_url, wait_until="domcontentloaded", timeout=20000)
        except Exception:
            await context.close(); await browser.close()
            return None

        selectors = [
            "a:has-text('Apply on company site')",
            "button:has-text('Apply on company site')",
            "a:has-text('Apply externally')",
            "button:has-text('Apply externally')",
            "a:has-text('Apply')",
            "button:has-text('Apply')",
            "a:has-text('Company site')",
            "button:has-text('Company site')",
        ]
        for sel in selectors:
            try:
                el = await page.wait_for_selector(sel, timeout=3000)
                if not el:
                    continue
                href = await el.get_attribute("href")
                if href and (is_whitelisted(href, whitelist) or _is_ats_host(_host(href))):
                    await context.close(); await browser.close()
                    return href
                try:
                    await el.click(timeout=3000)
                except Exception:
                    pass
                try:
                    await page.wait_for_load_state("domcontentloaded", timeout=6000)
                except PWTimeout:
                    pass
                final = page.url
                if is_whitelisted(final, whitelist) or _is_ats_host(_host(final)):
                    await context.close(); await browser.close()
                    return final
            except Exception:
                continue

        # Fallback: scan anchors
        try:
            anchors = await page.query_selector_all("a[href]")
            for a in anchors:
                try:
                    href = await a.get_attribute("href")
                    if href and (is_whitelisted(href, whitelist) or _is_ats_host(_host(href))):
                        await context.close(); await browser.close()
                        return href
                except Exception:
                    continue
        except Exception:
            pass
        await context.close(); await browser.close()
        return None


async def _ensure_login_state(browser, storage_path: str):
    # Storage state is persisted by context on close; here we just ensure directory exists
    os.makedirs(os.path.dirname(storage_path), exist_ok=True)


async def autofill_single(
    url: str,
    profile: Dict[str, Any],
    files: Dict[str, str],
    answers: Dict[str, str],
    whitelist: List[str],
    storage_state_path: str,
    pause_before_submit: bool = True,
    cfg: Dict[str, Any] | None = None,
    job: Dict[str, Any] | None = None,
    resume_text: str | None = None,
    progress_cb: Optional[Callable[[str], None]] = None,
) -> str:
    logger = logging.getLogger("personal_ats.apply")

    # Resolve non-whitelisted career links to ATS when possible
    if not is_whitelisted(url, whitelist):
        logger.info("URL not whitelisted; attempting to resolve: %s", url)
        if progress_cb:
            try:
                progress_cb(f"Resolving link: {url}")
            except Exception:
                pass
        final = await _httpx_follow(url)
        if final and (is_whitelisted(final, whitelist) or _is_ats_host(_host(final))):
            url = final
        else:
            resolved = await _pw_find_offsite_ats(url, whitelist)
            if resolved and (is_whitelisted(resolved, whitelist) or _is_ats_host(_host(resolved))):
                logger.info("Resolved offsite apply: %s -> %s", url, resolved)
                if progress_cb:
                    try:
                        progress_cb(f"Resolved to ATS: {resolved}")
                    except Exception:
                        pass
                url = resolved
            else:
                logger.warning("Could not resolve to ATS from %s; proceeding with generic filler.", url)
                if progress_cb:
                    try:
                        progress_cb("Proceeding with generic filler on non-ATS page")
                    except Exception:
                        pass

    host = urllib.parse.urlparse(url).netloc.lower()
    mod_path = SITE_MODULES.get(host)
    if not mod_path:
        # find by suffix
        for k, v in SITE_MODULES.items():
            if host.endswith(k):
                mod_path = v
                break
    if not mod_path:
        # Fallback to generic filler
        mod_path = "apply.sites.generic"

    module = __import__(mod_path, fromlist=["fill"])  # lazy import

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        await _ensure_login_state(browser, storage_state_path)
        context = await browser.new_context(storage_state=storage_state_path if os.path.exists(storage_state_path) else None)
        page = await context.new_page()
        if progress_cb:
            try:
                progress_cb(f"Opening: {url}")
            except Exception:
                pass
        await page.goto(url, wait_until="domcontentloaded")
        try:
            await page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            pass
        try:
            # ensure some interactive elements are present
            await page.wait_for_selector("input, button, textarea, select", timeout=15000)
        except Exception:
            pass
        status = "applied"
        try:
            # Optional login/register before filling
            try:
                manage_auth = bool((cfg or {}).get("apply", {}).get("manage_auth", True))
            except Exception:
                manage_auth = True
            if manage_auth:
                apply_cfg = (cfg or {}).get("apply", {}) or {}
                email_env = apply_cfg.get("email_env") or "APPLY_EMAIL"
                pwd_envs = apply_cfg.get("password_envs") or ["APPLY_PASSWORD", "APPLY_PASSWORD2"]
                email = os.environ.get(email_env)
                pwds = [os.environ.get(p) for p in pwd_envs if os.environ.get(p)]
                if email and pwds:
                    if progress_cb:
                        try:
                            progress_cb("Attempting login/register")
                        except Exception:
                            pass
                    try:
                        await login_or_register(page, email, pwds, progress_cb)
                    except Exception as e:
                        logger.debug("login/register error: %s", e)
            # If no provided answers, generate short answers for detected questions
            if not answers:
                # Site handlers will detect textareas and call answer_question as needed
                pass
            if progress_cb:
                try:
                    progress_cb("Filling application form")
                except Exception:
                    pass
            await module.fill(page, profile, files, answers or {}, cfg or {}, job or {}, resume_text or "")
            if pause_before_submit:
                if progress_cb:
                    try:
                        progress_cb("Paused before submit for review")
                    except Exception:
                        pass
                await page.pause()
            else:
                # Try a best-effort submit without pausing
                try:
                    selectors = [
                        "button[type='submit']",
                        "input[type='submit']",
                        "button:has-text('Submit')",
                        "button:has-text('Apply')",
                        "button:has-text('Continue')",
                    ]
                    for sel in selectors:
                        btn = await page.query_selector(sel)
                        if btn:
                            await btn.click()
                            await page.wait_for_load_state("networkidle", timeout=10000)
                            status = "applied"
                            if progress_cb:
                                try:
                                    progress_cb("Submitted application")
                                except Exception:
                                    pass
                            break
                except Exception as e:
                    logger.exception("Auto-submit failed: %s", e)
                    status = "needs_review"
        finally:
            # Persist storage state
            try:
                await context.storage_state(path=storage_state_path)
            except Exception as e:
                logger.debug("Persist storage failed: %s", e)
            # Save screenshot
            try:
                from utils import safe_filename
                company = profile.get("name") or "candidate"
                shot_dir = os.path.join("data", "docs")
                os.makedirs(shot_dir, exist_ok=True)
                out_path = os.path.join(shot_dir, safe_filename(company, "apply_screenshot", ".png"))
                await page.screenshot(path=out_path, full_page=True)
                if progress_cb:
                    try:
                        progress_cb(f"Saved screenshot: {out_path}")
                    except Exception:
                        pass
            except Exception:
                logger.debug("Screenshot save failed", exc_info=True)
            await context.close()
            await browser.close()
        return status


def clear_login_state(storage_state_path: str) -> None:
    try:
        if os.path.exists(storage_state_path):
            os.remove(storage_state_path)
    except Exception:
        pass


def run_batch_apply(
    jobs: List[Dict[str, Any]],
    config: Dict[str, Any],
    profile: Dict[str, Any],
    files: Dict[str, str],
    answers: Dict[str, str] | None = None,
    progress_cb: Optional[Callable[[str], None]] = None,
):
    answers = answers or {}
    whitelist = config.get("apply", {}).get("whitelist_domains", [])
    storage = config.get("apply", {}).get("keep_login_state_path", "data/state/chromium_state.json")
    pause = bool(config.get("apply", {}).get("pause_before_submit", True))

    # Preload resume_text and JD text for each job
    resume_path = (config.get("docs", {}) or {}).get("resume_current", "data/resume/current.pdf")
    resume_text = read_resume_text(resume_path)

    id_to_jd: Dict[int, str] = {}
    with get_session() as s:
        for job in jobs:
            jid = job.get("id")
            if not jid:
                continue
            dbj = s.get(JobModel, jid)
            if dbj:
                id_to_jd[jid] = dbj.jd_text or ""

    async def _runner():
        results: List[Tuple[int, str]] = []
        for job in jobs:
            url = job.get("url")
            if not url:
                continue
            try:
                jid = job.get("id")
                status = await autofill_single(
                    url, profile, files, answers, whitelist, storage, pause, config,
                    {**job, "jd_text": id_to_jd.get(jid, "")}, resume_text, progress_cb
                )
            except Exception as e:
                logging.getLogger("personal_ats.apply").exception("Apply failed for %s: %s", url, e)
                status = "needs_review"
            results.append((job.get("id"), status))
        return results

    return asyncio.run(_runner())
