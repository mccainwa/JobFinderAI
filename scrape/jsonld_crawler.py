from __future__ import annotations

from typing import List, Dict, Any

import httpx

from .search_utils import ddg_search
from .jsonld import parse_ld_json

SOURCE = "jsonld"


def _build_query(prefs: Dict[str, Any]) -> str:
    roles = prefs.get("roles") or []
    req = prefs.get("keywords_required") or []
    role_part = " OR ".join([f'"{r}"' for r in roles]) or "data scientist"
    kw_part = " ".join(req[:2])
    # broad search; many career pages include ld+json JobPosting blocks
    return f"({role_part}) {kw_part} site:careers.* OR site:jobs.* OR site:boards.*"


async def fetch_jobs(prefs: Dict[str, Any], max_results: int = 40) -> List[Dict[str, Any]]:
    query = _build_query(prefs)
    links = await ddg_search(query, max_results=max_results)
    out: List[Dict[str, Any]] = []
    async with httpx.AsyncClient(headers={"User-Agent": "personal-ats/0.1"}, timeout=20.0) as client:
        for url in links:
            try:
                r = await client.get(url)
                if r.status_code != 200:
                    continue
                items = parse_ld_json(r.text)
                for it in items:
                    it["source"] = SOURCE
                out.extend(items)
            except Exception:
                continue
    return out

