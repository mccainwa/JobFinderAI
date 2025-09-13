from __future__ import annotations

import httpx
from bs4 import BeautifulSoup
from datetime import datetime, timezone
import urllib.parse as up
import json


def _extract_text(el) -> str:
    try:
        return " ".join(el.get_text(" ", strip=True).split())
    except Exception:
        return ""


async def hydrate_job_link(url: str) -> dict | None:
    async with httpx.AsyncClient(follow_redirects=True, timeout=25, headers={"User-Agent": "personal-ats/0.1"}) as client:
        r = await client.get(url)
        r.raise_for_status()
        html = r.text
    soup = BeautifulSoup(html, "lxml")

    # Try JSON-LD JobPosting
    for tag in soup.find_all("script", {"type": "application/ld+json"}):
        try:
            data = json.loads(tag.string or "{}")
            if isinstance(data, list):
                for d in data:
                    if isinstance(d, dict) and d.get("@type") == "JobPosting":
                        dp = d.get("datePosted") or d.get("datePublished")
                        return {
                            "title": d.get("title") or "",
                            "company": (d.get("hiringOrganization") or {}).get("name") or "",
                            "location": (d.get("jobLocation") or {}).get("address", {}).get("addressLocality") or "",
                            "jd_text": _extract_text(soup),
                            "url": canonicalize(url),
                            "date_posted": dp or "",
                        }
            elif isinstance(data, dict) and data.get("@type") == "JobPosting":
                dp = data.get("datePosted") or data.get("datePublished")
                return {
                    "title": data.get("title") or "",
                    "company": (data.get("hiringOrganization") or {}).get("name") or "",
                    "location": (data.get("jobLocation") or {}).get("address", {}).get("addressLocality") or "",
                    "jd_text": _extract_text(soup),
                    "url": canonicalize(url),
                    "date_posted": dp or "",
                }
        except Exception:
            continue

    # Fallbacks
    title_el = soup.find("h1") or soup.find("h2") or soup.title
    title = title_el.get_text(strip=True) if title_el else ""
    jd = _extract_text(soup)
    return {
        "title": (title[:200] if title else ""),
        "company": "",
        "location": "",
        "jd_text": jd[:200000],
        "url": canonicalize(url),
        "date_posted": "",
    }


def canonicalize(url: str) -> str:
    try:
        u = up.urlparse(url)
        qs = up.parse_qs(u.query)
        qs = {k: v for k, v in qs.items() if not k.lower().startswith("utm")}
        return up.urlunparse((u.scheme, u.netloc, u.path, "", up.urlencode(qs, doseq=True), ""))
    except Exception:
        return url
