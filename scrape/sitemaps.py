from __future__ import annotations

from typing import List, Dict

import httpx
from bs4 import BeautifulSoup


SITEMAP_CANDIDATES = [
    "https://boards.greenhouse.io/sitemap.xml",
    "https://jobs.lever.co/sitemap.xml",
    "https://jobs.ashbyhq.com/sitemap.xml",
    "https://apply.workable.com/sitemap.xml",
]


async def fetch_jobs(prefs: Dict, max_results: int = 40) -> List[Dict]:
    out: List[Dict] = []
    async with httpx.AsyncClient(timeout=20.0, headers={"User-Agent": "personal-ats/0.1"}) as client:
        for u in SITEMAP_CANDIDATES:
            try:
                r = await client.get(u)
                if r.status_code != 200 or "xml" not in r.headers.get("content-type", ""):
                    continue
                soup = BeautifulSoup(r.text, "xml")
                for loc in soup.find_all("loc"):
                    link = (loc.text or "").strip()
                    if not link:
                        continue
                    out.append({
                        "title": "",
                        "company": "",
                        "url": link,
                        "location": "",
                        "jd_text": "",
                        "source": "sitemaps",
                    })
                    if len(out) >= max_results:
                        break
            except Exception:
                continue
            if len(out) >= max_results:
                break
    return out

