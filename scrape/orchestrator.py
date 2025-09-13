from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Tuple

from . import greenhouse_dir as gh_dir, lever_dir as lv_dir, ashby_dir as as_dir, workable_dir as wk_dir
from . import jsonld_crawler as jl_crawl
from . import google_cse as cse
from . import rss as rss_mod
from . import sitemaps as sm_mod
from .hydrate import canonicalize
from .dispatch import harvest_from_cse_links
from integrations.gmail_api import list_job_alert_links
from .hydrate import hydrate_job_link


def _within_days(date_str: str, days: int) -> bool:
    if not date_str:
        return True
    try:
        # Try ISO8601
        dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        return dt >= datetime.now(timezone.utc) - timedelta(days=days)
    except Exception:
        return True


async def run_discovery(cfg: Dict[str, Any], prefs: Dict[str, Any], breadth: str = "strict") -> Tuple[List[Dict], Dict[str, Any]]:
    disc = cfg.get("discovery", {}) or {}
    sources_enabled = set(disc.get("sources_enabled", ["greenhouse","lever","ashby","workable","jsonld","google_cse"]))
    max_total = int(disc.get("max_results_total", 300) or 300)
    days_back = int(disc.get("days_back", 30) or 30)

    tasks = []
    # Gmail inbox ingest (no quota)
    inbox = cfg.get("inbox", {}) or {}
    inbox_jobs: List[Dict[str, Any]] = []
    try:
        if bool(inbox.get("enabled", False)) and inbox.get("provider") == "gmail_api":
            links = list_job_alert_links(
                inbox.get("from_filters", []),
                inbox.get("subject_filters", []),
                int(inbox.get("days_back", 14) or 14),
            )
            # Hydrate links concurrently (lightweight)
            for u in links[:200]:
                try:
                    h = await hydrate_job_link(u)
                    if h and h.get("jd_text"):
                        h["source"] = h.get("source") or "gmail_inbox"
                        inbox_jobs.append(h)
                except Exception:
                    continue
    except Exception:
        pass
    if "greenhouse" in sources_enabled:
        tasks.append(gh_dir.fetch_jobs(prefs))
    if "lever" in sources_enabled:
        tasks.append(lv_dir.fetch_jobs(prefs))
    if "ashby" in sources_enabled:
        tasks.append(as_dir.fetch_jobs(prefs))
    if "workable" in sources_enabled:
        tasks.append(wk_dir.fetch_jobs(prefs))
    if "jsonld" in sources_enabled:
        tasks.append(jl_crawl.fetch_jobs(prefs))
    if "rss" in sources_enabled:
        tasks.append(rss_mod.fetch_jobs(prefs, max_results=80))
    if "sitemaps" in sources_enabled:
        tasks.append(sm_mod.fetch_jobs(prefs, max_results=120))
    cse_jobs: List[Dict[str, Any]] = []
    if "google_cse" in sources_enabled and bool(disc.get("use_google_cse", False)):
        # Stage A: discover board/company links via config-based CSE
        links = await cse.discover_via_cse(cfg, max_results=max_total)
        # Stage B: harvest boards for many jobs
        cse_jobs = await harvest_from_cse_links(links)

    res = await asyncio.gather(*tasks, return_exceptions=True)
    rows: List[Dict[str, Any]] = []
    per_source = {}
    for r in res:
        if isinstance(r, Exception):
            continue
        if r:
            src = r[0].get("source", "unknown")
            per_source[src] = per_source.get(src, 0) + len(r)
            rows.extend(r)
    # Include CSE harvest batch if any
    if cse_jobs:
        per_source["google_cse_harvest"] = len(cse_jobs)
        rows.extend(cse_jobs)
    # Include inbox jobs
    if inbox_jobs:
        per_source["gmail_inbox"] = per_source.get("gmail_inbox", 0) + len(inbox_jobs)
        rows.extend(inbox_jobs)

    # Dedup by canonical URL
    dedup = {}
    for r in rows:
        u = canonicalize(r.get("url", ""))
        if not u:
            continue
        r["url"] = u
        if u not in dedup:
            dedup[u] = r
        if len(dedup) >= max_total:
            break
    rows = list(dedup.values())

    # Recency filter if available
    if days_back:
        rows = [r for r in rows if _within_days(r.get("date_posted", ""), days_back)]

    meta = {
        "per_source": per_source,
        "total_after_dedup": len(rows),
        "max_total": max_total,
        "breadth": breadth,
    }
    return rows, meta
