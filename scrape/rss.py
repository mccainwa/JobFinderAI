from __future__ import annotations

from typing import List, Dict

import httpx


async def fetch_jobs(prefs: Dict, max_results: int = 40) -> List[Dict]:
    # Placeholder RSS collector; many ATS require per-company feed URLs
    # We gracefully return empty when no generic feeds exist.
    urls: List[str] = []
    out: List[Dict] = []
    async with httpx.AsyncClient(timeout=15.0, headers={"User-Agent": "personal-ats/0.1"}) as client:
        for u in urls:
            try:
                r = await client.get(u)
                if r.status_code != 200:
                    continue
                # Optionally parse with feedparser if installed
                try:
                    import feedparser  # type: ignore

                    feed = feedparser.parse(r.text)
                    for e in feed.entries:
                        out.append({
                            "title": getattr(e, "title", ""),
                            "company": "",
                            "url": getattr(e, "link", ""),
                            "location": "",
                            "jd_text": getattr(e, "summary", ""),
                            "source": "rss",
                        })
                        if len(out) >= max_results:
                            break
                except Exception:
                    continue
            except Exception:
                continue
            if len(out) >= max_results:
                break
    return out

