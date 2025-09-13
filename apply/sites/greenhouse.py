from __future__ import annotations

from typing import Dict, Any
import re
from generate.answers import answer_question


async def _fill_text(page, label: str, value: str):
    if not value:
        return
    # search by label text
    el = await page.query_selector(f"label:text('{label}')")
    if el:
        for_id = await el.get_attribute("for")
        if for_id:
            inp = await page.query_selector(f"#{for_id}")
            if inp:
                await inp.fill(value)
                return
    # fallback by placeholder/name/aria-label
    sel = (
        f"input[placeholder*='{label}'], textarea[placeholder*='{label}'], "
        f"input[aria-label*='{label}'], textarea[aria-label*='{label}'], "
        f"input[name*='{label.lower()}']"
    )
    inp = await page.query_selector(sel)
    if inp:
        await inp.fill(value)


async def _upload_file(page, label: str, path: str):
    if not path:
        return
    # look for file input
    inp = await page.query_selector("input[type='file']")
    if inp:
        await inp.set_input_files(path)


async def fill(page, profile: Dict[str, Any], files: Dict[str, str], answers: Dict[str, str], cfg: Dict[str, Any], job: Dict[str, Any], resume_text: str):
    p = profile or {}
    await _fill_text(page, "First name", p.get("name", "").split(" ")[0])
    await _fill_text(page, "Last name", p.get("name", "").split(" ")[-1])
    await _fill_text(page, "Email", p.get("email"))
    await _fill_text(page, "Phone", p.get("phone"))
    await _fill_text(page, "Location", p.get("location"))

    await _upload_file(page, "Resume", files.get("resume"))
    if files.get("cover"):
        await _upload_file(page, "Cover Letter", files.get("cover"))

    # Prefill any textarea questions with short answers
    textareas = await page.query_selector_all("textarea")
    eeo_block = re.compile(r"gender|race|ethnicity|veteran|disab", re.I)
    why_block = re.compile(r"why|motivation|about you|this role|this company|strength|weakness|fit", re.I)
    comp_block = re.compile(r"compensation|salary|pay|range|expectation", re.I)

    for ta in textareas:
        label_text = ""
        try:
            idv = await ta.get_attribute("id")
            if idv:
                lab = await page.query_selector(f"label[for='{idv}']")
                if lab:
                    label_text = (await lab.inner_text()) or ""
            if not label_text:
                parent_label = await ta.evaluate("(el)=> el.closest('label') && el.closest('label').innerText")
                if parent_label:
                    label_text = parent_label
        except Exception:
            pass

        key = label_text.strip() if label_text else (await ta.get_attribute("placeholder") or "")
        if not key:
            continue
        if eeo_block.search(key):
            continue
        if key in (answers or {}):
            await ta.fill(answers[key])
            continue
        q = key
        if why_block.search(key):
            try:
                a = await answer_question(q, resume_text, job.get("jd_text", ""), cfg)
            except Exception:
                a = "I’m happy to discuss during interviews."
            await ta.fill(a)
        elif comp_block.search(key):
            await ta.fill("Open to discussing a fair range for the role and location.")
