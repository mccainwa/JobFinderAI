from __future__ import annotations

from typing import List, Dict, Optional

import httpx
from bs4 import BeautifulSoup


SOURCE = "lever"


def parse_lever_listings(html: str, base_url: str) -> List[Dict]:
    soup = BeautifulSoup(html, "lxml")
    jobs = []
    for a in soup.select("a.posting-title, a[href*='/jobs/']"):
        title_el = a.select_one("h5, h3")
        title = (title_el.get_text(strip=True) if title_el else a.get_text(strip=True))
        url = a.get("href")
        if not url:
            continue
        if url.startswith("/"):
            base = base_url.rstrip("/")
            url = base + url
        jobs.append({"title": title, "url": url})
    # Dedup by URL
    seen = set()
    out = []
    for j in jobs:
        if j["url"] in seen:
            continue
        seen.add(j["url"])
        out.append(j)
    return out


def extract_job_detail(html: str) -> Dict:
    soup = BeautifulSoup(html, "lxml")
    # Try JSON-LD first
    for script in soup.select('script[type="application/ld+json"]'):
        try:
            import json

            data = json.loads(script.get_text(strip=True))
            if isinstance(data, dict) and data.get("@type") == "JobPosting":
                desc = data.get("description", "")
                jd_text = BeautifulSoup(desc, "lxml").get_text("\n", strip=True)
                title = data.get("title")
                company = (
                    data.get("hiringOrganization", {}).get("name")
                    or data.get("name")
                    or ""
                )
                loc = data.get("jobLocation") or None
                return {
                    "title": title,
                    "company": company,
                    "jd_text": jd_text,
                    "location": loc,
                }
        except Exception:
            continue
    # Fallback: standard Lever markup
    desc = soup.select_one("div.description, .content, #content")
    jd_text = desc.get_text("\n", strip=True) if desc else soup.get_text("\n", strip=True)
    title = (soup.select_one("h2.title") or soup.select_one("h1") or soup.title or {}).get_text(strip=True)
    company = ""
    return {"title": title, "company": company, "location": None, "jd_text": jd_text}


async def fetch_jobs(companies: Optional[List[str]] = None, query: Optional[str] = None) -> List[Dict]:
    results: List[Dict] = []
    companies = companies or []
    timeout = httpx.Timeout(20.0)
    async with httpx.AsyncClient(timeout=timeout, headers={"User-Agent": "personal-ats/0.1"}) as client:
        for company in companies:
            board_url = f"https://jobs.lever.co/{company.strip()}"
            try:
                resp = await client.get(board_url)
                if resp.status_code != 200:
                    continue
                listings = parse_lever_listings(resp.text, board_url)
                for item in listings:
                    try:
                        dresp = await client.get(item["url"])
                        if dresp.status_code != 200:
                            continue
                        detail = extract_job_detail(dresp.text)
                        title = detail.get("title") or item.get("title") or ""
                        company_name = detail.get("company") or company
                        results.append(
                            {
                                "title": title,
                                "company": company_name,
                                "url": item["url"],
                                "location": detail.get("location"),
                                "jd_text": detail.get("jd_text", ""),
                                "source": SOURCE,
                            }
                        )
                    except Exception:
                        continue
            except Exception:
                continue
    return results

