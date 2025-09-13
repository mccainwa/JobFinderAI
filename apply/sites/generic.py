from __future__ import annotations

from typing import Dict, Any

from generate.answers import answer_question
from generate.cover_letter import draft_cover_letter


async def _fill_text(page, label: str, value: str):
    if not value:
        return
    # by label[for]
    el = await page.query_selector(f"label:has-text('{label}')")
    if el:
        for_id = await el.get_attribute("for")
        if for_id:
            inp = await page.query_selector(f"#{for_id}")
            if inp:
                try:
                    await inp.fill(value)
                    return
                except Exception:
                    pass
    # Try common input attributes
    candidates = [
        f"input[placeholder*='{label}']",
        f"textarea[placeholder*='{label}']",
        f"input[aria-label*='{label}']",
        f"textarea[aria-label*='{label}']",
        f"input[name*='{label.lower()}']",
        f"textarea[name*='{label.lower()}']",
    ]
    for sel in candidates:
        try:
            inp = await page.query_selector(sel)
            if inp:
                await inp.fill(value)
                return
        except Exception:
            continue


async def _upload_best_effort(page, resume_path: str | None, cover_path: str | None):
    # Try to attach to any file inputs; resume first
    try:
        # Common explicit inputs
        explicit = ["input#resume", "input[name='resume']", "input[id*='resume']", "input[name*='resume']"]
        for sel in explicit:
            try:
                el = await page.query_selector(sel)
                if el and resume_path:
                    await el.set_input_files(resume_path)
                    return
            except Exception:
                continue
        file_inputs = await page.query_selector_all("input[type='file']")
        idx = 0
        for inp in file_inputs:
            try:
                if resume_path and idx == 0:
                    await inp.set_input_files(resume_path)
                elif cover_path:
                    await inp.set_input_files(cover_path)
                idx += 1
            except Exception:
                continue
    except Exception:
        pass


async def _ai_fill_textareas(page, cfg: Dict[str, Any], job: Dict[str, Any], resume_text: str) -> None:
    try:
        tas = await page.query_selector_all("textarea")
        jd_text = (job or {}).get("jd_text", "")
        for ta in tas[:3]:
            try:
                # If this looks like a cover/message field, generate a full cover letter
                ph = await ta.get_attribute("placeholder")
                al = await ta.get_attribute("aria-label")
                looks_cover = any(
                    t in (ph or "").lower() + (al or "").lower() for t in ["cover", "message", "hiring team", "motivation"]
                )
                if looks_cover:
                    provider = (cfg.get("ai", {}) or {}).get("provider", "ollama")
                    model = (cfg.get("ai", {}) or {}).get("model", "llama3")
                    api_env = (cfg.get("ai", {}) or {}).get("openai_api_key_env", "OPENAI_API_KEY")
                    text = await draft_cover_letter(
                        resume_text or "",
                        jd_text or "",
                        cfg.get("profile", {}) or {},
                        provider,
                        model,
                        api_env,
                        company=(job or {}).get("company"),
                        role=(job or {}).get("title"),
                    )
                else:
                    q = ph or al or "Brief motivation"
                    text = await answer_question(q, resume_text or "", jd_text or "", cfg or {})
                if text:
                    await ta.fill(text[:1200])
            except Exception:
                continue
    except Exception:
        pass


async def fill(page, profile: Dict[str, Any], files: Dict[str, str], answers: Dict[str, str], cfg: Dict[str, Any], job: Dict[str, Any], resume_text: str) -> None:
    p = profile or {}
    name_parts = (p.get("name") or "").split()
    first = name_parts[0] if name_parts else ""
    last = name_parts[-1] if len(name_parts) > 1 else ""

    await _fill_text(page, "First name", first)
    await _fill_text(page, "Last name", last)
    await _fill_text(page, "Full name", p.get("name"))
    await _fill_text(page, "Name", p.get("name"))
    await _fill_text(page, "Email", p.get("email"))
    await _fill_text(page, "Phone", p.get("phone"))
    await _fill_text(page, "Location", p.get("location"))

    await _upload_best_effort(page, files.get("resume"), files.get("cover"))

    # Provide explicit answers if given
    try:
        if answers:
            for k, v in answers.items():
                await _fill_text(page, k, v)
    except Exception:
        pass

    # AI-assisted textareas
    await _ai_fill_textareas(page, cfg, job, resume_text)

    # Select dropdown defaults
    try:
        selects = await page.query_selector_all("select")
        for s in selects:
            try:
                await s.select_option(index=1)
            except Exception:
                continue
    except Exception:
        pass
