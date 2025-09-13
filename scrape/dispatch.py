from __future__ import annotations

import asyncio
from urllib.parse import urlparse
from typing import List, Dict, Tuple

from .greenhouse_dir import harvest_greenhouse_board
from .lever_dir import harvest_lever_board
from .ashby_dir import harvest_ashby_board
from .workable_dir import harvest_workable_board


def classify_ats(url: str) -> str | None:
    host = (urlparse(url).hostname or "").lower()
    if "boards.greenhouse.io" in host:
        return "greenhouse"
    if "jobs.lever.co" in host:
        return "lever"
    if "jobs.ashbyhq.com" in host:
        return "ashby"
    if "apply.workable.com" in host:
        return "workable"
    return None


def board_root(url: str) -> str:
    p = urlparse(url)
    parts = [x for x in p.path.split("/") if x]
    if "boards.greenhouse.io" in p.netloc and len(parts) >= 1:
        return f"{p.scheme}://{p.netloc}/{parts[0]}"
    if "jobs.lever.co" in p.netloc and len(parts) >= 1:
        return f"{p.scheme}://{p.netloc}/{parts[0]}"
    if "jobs.ashbyhq.com" in p.netloc and len(parts) >= 1:
        return f"{p.scheme}://{p.netloc}/{parts[0]}"
    if "apply.workable.com" in p.netloc and len(parts) >= 1:
        return f"{p.scheme}://{p.netloc}/{parts[0]}/"
    return f"{p.scheme}://{p.netloc}"


async def harvest_from_cse_links(links: List[Dict]) -> List[Dict]:
    boards: dict[Tuple[str, str], None] = {}
    for l in links:
        url = l.get("url")
        if not url:
            continue
        ats = classify_ats(url)
        if not ats:
            continue
        root = board_root(url)
        boards.setdefault((ats, root), None)

    jobs: List[Dict] = []
    tasks = []
    for (ats, root) in boards.keys():
        if ats == "greenhouse":
            tasks.append(harvest_greenhouse_board(root))
        elif ats == "lever":
            tasks.append(harvest_lever_board(root))
        elif ats == "ashby":
            tasks.append(harvest_ashby_board(root))
        elif ats == "workable":
            tasks.append(harvest_workable_board(root))

    if tasks:
        results = await asyncio.gather(*tasks, return_exceptions=True)
        for r in results:
            if isinstance(r, list):
                jobs.extend(r)
    return jobs

