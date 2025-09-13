from __future__ import annotations

import os
import math
from typing import List, Dict, Any, Tuple

import httpx

from .hydrate import hydrate_job_link
from .query_builder import build_query_batches, ROLE_SYNONYMS_DEFAULT
from .cse_guard import cse_calls_today, incr_cse_calls, cache_get, cache_set
from urllib.parse import urlencode


SOURCE = "google_cse"

ATS_SITES = [
    "boards.greenhouse.io",
    "jobs.lever.co",
    "jobs.ashbyhq.com",
    "apply.workable.com",
    "smartrecruiters.com",
    "myworkdayjobs.com",
    "icims.com",
    "bamboohr.com",
    "recruitee.com",
    "jobvite.com",
    "greenhouse.io",
    "ashbyhq.com",
]

LAST_ERRORS: List[str] = []


def _or_block(words: List[str]) -> str:
    words = [w for w in (words or []) if w]
    return "(" + " OR ".join((f'"{w}"' if " " in w else w) for w in words) + ")" if words else ""


def build_queries(roles, req_kw, nice_kw, locations) -> List[Tuple[str, str]]:
    role_q = _or_block(roles)
    req_q = " ".join(req_kw or [])
    nice_q = " ".join((nice_kw or [])[:3])
    base = " ".join([role_q, req_q, nice_q]).strip() or "job"
    queries: List[Tuple[str, str]] = []
    hosts = ATS_SITES
    locs = locations or []
    if locs:
        for host in hosts:
            for loc in locs:
                queries.append((f'{base} "{loc}"', host))
    else:
        for host in hosts:
            queries.append((base, host))
    seen = set()
    out = []
    for q, h in queries:
        if (q, h) not in seen and len(q) <= 256:
            seen.add((q, h))
            out.append((q, h))
    return out[:20]


async def _call_cse(client, key, cx, q, host, start=1, num=10, cache_days=7):
    url = "https://www.googleapis.com/customsearch/v1"
    params = {
        "key": key,
        "cx": cx,
        "q": q,
        "num": num,
        "start": start,
        "safe": "off",
        "fields": "items(link,title,snippet),searchInformation(totalResults)",
        "siteSearch": host,
    }
    # Cache key and lookup
    cache_key = f"{host}?{urlencode({'q': q, 'start': start, 'num': num})}"
    cached = cache_get(cache_key, max_age_days=cache_days)
    if cached is not None:
        return cached, False

    r = await client.get(url, params=params, timeout=20)
    try:
        r.raise_for_status()
    except Exception as e:
        try:
            data = r.json()
            err = data.get("error", {}).get("message")
            if err:
                LAST_ERRORS.append(f"HTTP {r.status_code}: {err}")
        except Exception:
            LAST_ERRORS.append(f"HTTP {r.status_code}: {r.text[:200]}")
        raise
    data = r.json()
    cache_set(cache_key, data)
    incr_cse_calls(1)
    return data, True


async def discover_via_cse_legacy(roles, req_kw, nice_kw, locations=None, max_results=40, role_synonyms=None, per_host_cap=60):
    key = os.getenv("GOOGLE_CSE_API_KEY")
    cx = os.getenv("GOOGLE_CSE_CX")
    if not key or not cx:
        return []
    # Build many short queries
    batches = build_query_batches(roles, req_kw, nice_kw, locations, role_synonyms or {}, max_queries=40)
    results = []
    per_host_count = {h: 0 for h in ATS_SITES}
    async with httpx.AsyncClient() as client:
        for q in batches:
            for host in ATS_SITES:
                if per_host_count.get(host, 0) >= per_host_cap or len(results) >= max_results:
                    continue
                try:
                    data = await _call_cse(client, key, cx, q, host, start=1)
                except Exception:
                    continue
                items = data.get("items", []) or []
                for it in items:
                    if per_host_count.get(host, 0) >= per_host_cap or len(results) >= max_results:
                        break
                    link = it.get("link")
                    if not link:
                        continue
                    results.append({"url": link, "title": it.get("title"), "source_host": host})
                    per_host_count[host] = per_host_count.get(host, 0) + 1
                try:
                    total = int(data.get("searchInformation", {}).get("totalResults", "0") or "0")
                except Exception:
                    total = 0
                pages = min(math.ceil(min(total, max_results) / 10), 3)
                for p in range(2, pages + 1):
                    if per_host_count.get(host, 0) >= per_host_cap or len(results) >= max_results:
                        break
                    start = (p - 1) * 10 + 1
                    try:
                        data = await _call_cse(client, key, cx, q, host, start=start)
                    except Exception:
                        break
                    items = data.get("items", []) or []
                    for it in items:
                        if per_host_count.get(host, 0) >= per_host_cap or len(results) >= max_results:
                            break
                        link = it.get("link")
                        if not link:
                            continue
                        results.append({"url": link, "title": it.get("title"), "source_host": host})
                        per_host_count[host] = per_host_count.get(host, 0) + 1
            if len(results) >= max_results:
                break
    dedup = {}
    for r in results:
        u = r.get("url")
        if u and u not in dedup:
            dedup[u] = r
    return list(dedup.values())[:max_results]


async def discover_via_cse(config: Dict[str, Any], max_results: int = 60) -> List[Dict[str, Any]]:
    LAST_ERRORS.clear()
    key = os.getenv("GOOGLE_CSE_API_KEY")
    cx = os.getenv("GOOGLE_CSE_CX")
    if not key or not cx:
        return []
    prefs = config.get("preferences", {}) or {}
    roles = prefs.get("roles", [])
    req = prefs.get("keywords_required", [])
    nice = prefs.get("keywords_nice", [])
    locs = prefs.get("locations", [])
    role_syn = dict(ROLE_SYNONYMS_DEFAULT)
    role_syn.update(prefs.get("role_synonyms", {}) or {})
    disc = config.get("discovery", {}) or {}
    # Respect daily cap
    daily_cap = int(disc.get("cse_daily_cap", 120) or 120)
    if cse_calls_today() >= daily_cap:
        return []
    q_limit = int(disc.get("cse_queries_per_run", 20) or 20)
    pages_per_q = int(disc.get("cse_pages_per_query", 2) or 2)
    cache_days = int(disc.get("cse_cache_days", 7) or 7)

    # Build short, high-recall queries
    queries = build_query_batches(roles, req, nice, locs, role_syn, max_queries=q_limit)

    results: List[Dict[str, Any]] = []
    async with httpx.AsyncClient() as client:
        import random as _rnd
        hosts = ATS_SITES[:]
        _rnd.shuffle(hosts)
        for q in queries:
            for host in hosts[:5]:
                try:
                    data, _ = await _call_cse(client, key, cx, q, host, start=1, num=10, cache_days=cache_days)
                except Exception:
                    continue
                items = data.get("items", []) or []
                for it in items:
                    results.append({"url": it.get("link"), "title": it.get("title"), "source_host": host})
                try:
                    total = int(data.get("searchInformation", {}).get("totalResults", "0") or "0")
                except Exception:
                    total = 0
                pages = max(1, min(pages_per_q, 3))
                for p in range(2, pages + 1):
                    start = (p - 1) * 10 + 1
                    try:
                        data, _ = await _call_cse(client, key, cx, q, host, start=start, num=10, cache_days=cache_days)
                    except Exception:
                        break
                    items = data.get("items", []) or []
                    for it in items:
                        results.append({"url": it.get("link"), "title": it.get("title"), "source_host": host})
                if len(results) >= max_results:
                    break
            if len(results) >= max_results:
                break

        # Fallback: role-only, whole web; then filter by known ATS hosts
        if not results:
            for q in build_query_batches(roles, [], [], [], role_syn, max_queries=10):
                params = {"key": key, "cx": cx, "q": q, "num": 10, "safe": "off"}
                try:
                    r = await client.get("https://www.googleapis.com/customsearch/v1", params=params, timeout=20)
                    r.raise_for_status()
                except Exception:
                    continue
                data = r.json()
                items = data.get("items", []) or []
                for it in items:
                    link = it.get("link")
                    if link and any(h in link for h in ATS_SITES):
                        results.append({"url": link, "title": it.get("title"), "source_host": "broad"})
                if len(results) >= max_results:
                    break

    # Dedup by URL
    dedup = {}
    for r in results:
        u = r.get("url")
        if u and u not in dedup:
            dedup[u] = r
    return list(dedup.values())[:max_results]


def get_last_errors() -> List[str]:
    return LAST_ERRORS[:]


async def fetch_jobs(prefs: Dict[str, Any], cfg: Dict[str, Any], max_results: int = 40, breadth: str = "strict") -> List[Dict[str, Any]]:
    disc = cfg.get("discovery", {}) or {}
    if not disc.get("use_google_cse", False):
        return []
    roles = prefs.get("roles") or []
    req = prefs.get("keywords_required") or []
    nice = prefs.get("keywords_nice") or []
    locs = prefs.get("locations") or []
    per_host_cap = int(disc.get("per_host_cap", 60) or 60)
    role_synonyms = (prefs.get("role_synonyms") or {})
    # Prefer new config-based discovery
    links = await discover_via_cse(cfg, max_results=max_results)
    if not links:
        links = await discover_via_cse_legacy(roles, req, nice, locs, max_results=max_results, role_synonyms=role_synonyms, per_host_cap=per_host_cap)
    # Adaptive broaden if few results and breadth is relaxed
    if breadth != "strict" and len(links) < int(disc.get("min_result_goal", 80) or 80):
        # Rebuild with only roles (plus synonyms), drop locations/nice
        links2 = await discover_via_cse_legacy(roles, req_kw=[], nice_kw=[], locations=[], max_results=max_results, role_synonyms=role_synonyms, per_host_cap=per_host_cap)
        # Dedup
        urls = set(l.get("url") for l in links)
        for l in links2:
            if l.get("url") not in urls:
                links.append(l)
    # Hydrate
    jobs: List[Dict[str, Any]] = []
    for ln in links:
        url = ln.get("url")
        if not url:
            continue
        try:
            h = await hydrate_job_link(url)
            if h and h.get("jd_text"):
                h["source"] = SOURCE
                jobs.append(h)
        except Exception:
            continue
    return jobs
