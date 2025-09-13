from __future__ import annotations

from functools import lru_cache
from typing import Dict, List, Any, Tuple
import hashlib


def _tokenize(text: str) -> set:
    import re

    return set(re.findall(r"[A-Za-z0-9_#+\.]+", (text or "").lower()))


def _jaccard_similarity(a: str, b: str) -> float:
    A, B = _tokenize(a), _tokenize(b)
    if not A or not B:
        return 0.0
    inter = len(A & B)
    union = len(A | B)
    return inter / union if union else 0.0


@lru_cache(maxsize=1)
def _get_st_model():
    try:
        from sentence_transformers import SentenceTransformer

        return SentenceTransformer("all-MiniLM-L6-v2")
    except Exception:
        return None


def _cosine(a, b) -> float:
    import math

    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def score_job(resume_text: str, jd_text: str, prefs: Dict[str, Any]) -> float:
    base_score = 0.0
    model = _get_st_model()
    if model is not None:
        try:
            emb = model.encode([resume_text or "", jd_text or ""], normalize_embeddings=True)
            base_score = float(_cosine(emb[0], emb[1]))
        except Exception:
            base_score = _jaccard_similarity(resume_text, jd_text)
    else:
        base_score = _jaccard_similarity(resume_text, jd_text)

    # Discovery-first: don't hard-require; use boosts and penalties
    prefs = prefs or {}
    required = set(map(str.lower, prefs.get("keywords_required", []) or []))
    nice = set(map(str.lower, prefs.get("keywords_nice", []) or []))
    exclude = set(map(str.lower, prefs.get("keywords_exclude", []) or []))
    jd_tokens = _tokenize(jd_text)

    # Keyword boosts/penalties
    boost = 0.0
    for kw in required:
        if kw.lower() in jd_tokens:
            boost += 0.05
    for kw in nice:
        if kw.lower() in jd_tokens:
            boost += 0.02
    for kw in exclude:
        if kw.lower() in jd_tokens:
            boost -= 0.05

    # Work mode boosts
    mode_kw = (prefs.get("mode_keywords") or {})
    if isinstance(mode_kw, dict):
        # score if resume/user prefers a mode and jd mentions it
        if "remote" in mode_kw and any(k in jd_tokens for k in _tokenize(" ".join(mode_kw["remote"]))):
            boost += 0.02
        if "hybrid" in mode_kw and any(k in jd_tokens for k in _tokenize(" ".join(mode_kw["hybrid"]))):
            boost += 0.01
        if "onsite" in mode_kw and any(k in jd_tokens for k in _tokenize(" ".join(mode_kw["onsite"]))):
            boost += 0.005

    # Location signal (tiny)
    for loc in (prefs.get("locations") or []):
        if loc and any(tok in jd_tokens for tok in _tokenize(loc)):
            boost += 0.01

    score = max(0.0, min(1.0, base_score + boost))
    return score


def _sig(text: str) -> str:
    return hashlib.sha1((text or "").encode("utf-8", errors="ignore")).hexdigest()


def rank_jobs(
    jobs: List[Dict[str, Any]],
    resume_text: str,
    prefs: Dict[str, Any],
    top_k_per_source: int | None = None,
    top_m_global: int | None = None,
) -> List[Dict[str, Any]]:
    ranked = []
    for j in jobs:
        s = score_job(resume_text, j.get("jd_text", ""), prefs)
        rec = dict(j)
        rec["score"] = s
        ranked.append(rec)

    ranked.sort(key=lambda x: x.get("score", 0.0), reverse=True)

    if top_k_per_source:
        grouped: Dict[str, List[Dict[str, Any]]] = {}
        for r in ranked:
            grouped.setdefault(r.get("source", ""), []).append(r)
        trimmed = []
        for src, lst in grouped.items():
            trimmed.extend(lst[:top_k_per_source])
        ranked = sorted(trimmed, key=lambda x: x.get("score", 0.0), reverse=True)

    if top_m_global:
        ranked = ranked[:top_m_global]

    return ranked
