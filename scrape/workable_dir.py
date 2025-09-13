from __future__ import annotations

from typing import List, Dict, Any

import httpx
from bs4 import BeautifulSoup

from .search_utils import ddg_search
from .workable import extract_job_detail as wk_extract

SOURCE = "workable"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; JobHarvester/1.0)",
    "Accept-Language": "en-US,en;q=0.8",
}


def _build_query(prefs: Dict[str, Any]) -> str:
    roles = prefs.get("roles") or []
    req = prefs.get("keywords_required") or []
    nice = prefs.get("keywords_nice") or []
    role_part = " OR ".join([f'"{r}"' for r in roles]) or "data scientist"
    kw_part = " ".join(req[:3] + nice[:2])
    return f"site:apply.workable.com ({role_part}) {kw_part}"


async def fetch_jobs(prefs: Dict[str, Any], max_results: int = 40) -> List[Dict[str, Any]]:
    query = _build_query(prefs)
    links = await ddg_search(query, max_results=max_results)
    out: List[Dict[str, Any]] = []
    async with httpx.AsyncClient(timeout=20.0, headers={"User-Agent": "personal-ats/0.1"}) as client:
        for url in links:
            if "/jobs/" not in url:
                continue
            try:
                resp = await client.get(url)
                if resp.status_code != 200:
                    continue
                detail = wk_extract(resp.text)
                title = detail.get("title") or ""
                company = detail.get("company") or ""
                if not title:
                    soup = BeautifulSoup(resp.text, "lxml")
                    title = (soup.select_one("h1,h2") or soup.title or {}).get_text(strip=True)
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


async def harvest_workable_board(board_url: str) -> List[Dict[str, Any]]:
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
            for a in soup.select("a[href*='/view/']"):
                href = a.get("href") or ""
                if not href:
                    continue
                job_url = href if href.startswith("http") else f"{board_url.rstrip('/')}/{href.lstrip('/')}"
                jr = await client.get(job_url)
                if jr.status_code >= 400:
                    continue
                jsoup = BeautifulSoup(jr.text, "lxml")
                loc = ""
                loc_el = jsoup.find("span", attrs={"data-ui": "job-location"})
                if loc_el:
                    loc = loc_el.get_text(strip=True)
                desc = " ".join(jsoup.get_text(" ", strip=True).split())
                title_final = (jsoup.select_one("h1") or a).get_text(strip=True)
                jobs.append(
                    {
                        "title": title_final,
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
