from __future__ import annotations

import asyncio
from typing import List

import httpx
from bs4 import BeautifulSoup


DDG_HTML = "https://duckduckgo.com/html/"


async def ddg_search(query: str, max_results: int = 20) -> List[str]:
    params = {"q": query}
    urls: List[str] = []
    async with httpx.AsyncClient(headers={"User-Agent": "personal-ats/0.1"}, timeout=20.0) as client:
        try:
            r = await client.post(DDG_HTML, data=params)
            if r.status_code != 200:
                return []
            soup = BeautifulSoup(r.text, "lxml")
            for a in soup.select("a.result__a"):
                href = a.get("href")
                if href and href.startswith("http"):
                    urls.append(href)
                    if len(urls) >= max_results:
                        break
        except Exception:
            return []
    return urls

