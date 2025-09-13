from __future__ import annotations

from typing import List, Dict

import httpx
from bs4 import BeautifulSoup


SOURCE = "jsonld"


def parse_ld_json(html: str) -> List[Dict]:
    out: List[Dict] = []
    soup = BeautifulSoup(html, "lxml")
    for script in soup.select('script[type="application/ld+json"]'):
        try:
            import json

            data = json.loads(script.get_text(strip=True))
            items = data if isinstance(data, list) else [data]
            for item in items:
                if not isinstance(item, dict):
                    continue
                if item.get("@type") == "JobPosting":
                    title = item.get("title", "")
                    company = (
                        item.get("hiringOrganization", {}).get("name")
                        or item.get("name")
                        or ""
                    )
                    desc_html = item.get("description", "")
                    jd_text = BeautifulSoup(desc_html, "lxml").get_text("\n", strip=True)
                    url = item.get("hiringOrganization", {}).get("sameAs") or item.get("url") or ""
                    loc = (
                        item.get("jobLocation", {})
                        .get("address", {})
                        .get("addressLocality")
                        if isinstance(item.get("jobLocation"), dict)
                        else None
                    )
                    out.append(
                        {
                            "title": title,
                            "company": company,
                            "url": url,
                            "location": loc,
                            "jd_text": jd_text,
                            "source": SOURCE,
                        }
                    )
        except Exception:
            continue
    return out


async def fetch_jobs(urls: List[str]) -> List[Dict]:
    results: List[Dict] = []
    async with httpx.AsyncClient(headers={"User-Agent": "personal-ats/0.1"}) as client:
        for url in urls:
            try:
                resp = await client.get(url)
                if resp.status_code != 200:
                    continue
                results.extend(parse_ld_json(resp.text))
            except Exception:
                continue
    return results

