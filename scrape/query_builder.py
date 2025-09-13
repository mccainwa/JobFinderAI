from __future__ import annotations

import random

ROLE_SYNONYMS_DEFAULT = {
    "Bioinformatics Scientist": ["Bioinformatics", "Computational Biologist", "Bioinformatics Engineer"],
    "Data Scientist": ["Data Scientist", "Applied Scientist"],
    "Machine Learning Engineer": ["Machine Learning Engineer", "ML Engineer", "AI Engineer"],
    "AI Product Manager": ["AI Product Manager", "Product Manager AI"],
}


def _quote(term: str) -> str:
    t = term.strip()
    return f'"{t}"' if " " in t else t


def _or_block(terms):
    terms = [t for t in terms if t]
    if not terms:
        return ""
    return "(" + " OR ".join(_quote(t) for t in terms) + ")"


def build_query_batches(
    roles,  # list[str]
    req_kw,  # list[str]
    nice_kw,  # list[str]
    locations,  # list[str]
    role_synonyms=None,  # dict
    max_queries=40,
):
    """Generate many short, high-recall queries. Prefer quoted role phrases + 1 skill + 1 location."""
    role_synonyms = role_synonyms or ROLE_SYNONYMS_DEFAULT

    # Expand roles to synonyms/aliases (quoted phrases)
    role_terms = []
    for r in (roles or []):
        alts = role_synonyms.get(r, [])
        role_terms.extend([r] + alts)
    role_terms = list(dict.fromkeys([rt for rt in role_terms if rt]))

    # Keep skill terms short & relevant
    req_kw = [k for k in (req_kw or []) if k]
    nice_kw = [k for k in (nice_kw or []) if k]
    skill_terms = list(dict.fromkeys(req_kw + nice_kw))
    if not skill_terms:
        skill_terms = ["Python", "SQL", "AWS", "R", "Docker", "Genomics"]

    # Locations set (include Remote as a phrase)
    locations = [l for l in (locations or []) if l]
    if "Remote" not in [l.lower().capitalize() for l in locations]:
        locations = ["Remote"] + locations

    # 3 tiers of queries, all short:
    # T1: role only
    # T2: role + one skill
    # T3: role + one skill + one location
    queries = []

    # T1
    for r in role_terms:
        queries.append(f"{_quote(r)}")

    # T2
    for r in role_terms:
        for s in skill_terms[:6]:
            queries.append(f"{_quote(r)} {_quote(s)}")

    # T3
    for r in role_terms:
        for s in skill_terms[:6]:
            for loc in locations[:3]:
                queries.append(f"{_quote(r)} {_quote(s)} {_quote(loc)}")

    # Dedup, shuffle, trim
    queries = list(dict.fromkeys(queries))
    random.shuffle(queries)
    return queries[:max_queries]
