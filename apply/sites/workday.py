from __future__ import annotations

from typing import Dict, Any, Optional
import os

from . import generic as generic_fill


async def _set_files(page, selectors: list[str], path: Optional[str]) -> bool:
    if not path:
        return False
    for sel in selectors:
        try:
            el = await page.query_selector(sel)
            if el:
                try:
                    await el.set_input_files(path)
                    return True
                except Exception:
                    continue
        except Exception:
            continue
    return False


async def _resume_first(page, resume_path: Optional[str]) -> None:
    if not resume_path:
        return
    selectors = [
        "input[type='file']",
        "input[data-automation-id*='fileUploadInput']",
        "input[id*='resume']",
        "input[name*='resume']",
    ]
    await _set_files(page, selectors, resume_path)
    try:
        await page.wait_for_timeout(1200)
    except Exception:
        pass


async def _ensure_confirm_email(page, email: Optional[str]) -> None:
    if not email:
        return
    sels = [
        "input[type='email'][name*='confirm']",
        "input[type='email'][id*='confirm']",
        "input[name*='emailConfirm']",
        "input[id*='emailConfirm']",
        "input[name*='email2']",
        "input[id*='email2']",
        "input[placeholder*='Confirm']",
    ]
    for sel in sels:
        try:
            el = await page.query_selector(sel)
            if el:
                try:
                    await el.fill(email)
                    return
                except Exception:
                    try:
                        await el.evaluate(
                            """
                            (node, val) => {
                              node.value = val;
                              node.dispatchEvent(new Event('input', { bubbles: true }));
                              node.dispatchEvent(new Event('change', { bubbles: true }));
                            }
                            """,
                            email,
                        )
                        return
                    except Exception:
                        continue
        except Exception:
            continue


async def _fill_profiles(page, cfg: Dict[str, Any]) -> None:
    links = (cfg.get("profile", {}) or {}).get("links", {}) or {}
    linkedin = links.get("linkedin") or links.get("LinkedIn")
    github = links.get("github") or links.get("GitHub")
    website = links.get("website") or links.get("portfolio")
    if linkedin:
        for sel in [
            "input[name*='linkedin']",
            "input[id*='linkedin']",
            "input[placeholder*='LinkedIn']",
            "input[aria-label*='LinkedIn']",
        ]:
            try:
                el = await page.query_selector(sel)
                if el:
                    await el.fill(linkedin)
                    break
            except Exception:
                continue
    if github:
        for sel in [
            "input[name*='github']",
            "input[id*='github']",
            "input[placeholder*='GitHub']",
            "input[aria-label*='GitHub']",
        ]:
            try:
                el = await page.query_selector(sel)
                if el:
                    await el.fill(github)
                    break
            except Exception:
                continue
    if website:
        for sel in [
            "input[name*='website']",
            "input[id*='website']",
            "input[placeholder*='website']",
            "input[name*='portfolio']",
        ]:
            try:
                el = await page.query_selector(sel)
                if el:
                    await el.fill(website)
                    break
            except Exception:
                continue


async def fill(page, profile: Dict[str, Any], files: Dict[str, str], answers: Dict[str, str], cfg: Dict[str, Any], job: Dict[str, Any], resume_text: str) -> None:
    # 1) Upload resume first to trigger Workday autofill
    await _resume_first(page, files.get("resume"))
    try:
        await page.wait_for_selector("input, textarea, select", timeout=3000)
    except Exception:
        pass

    # 2) Use generic filler for text, AI answers, cover, etc.
    await generic_fill.fill(page, profile, files, answers, cfg, job, resume_text)

    # 3) Re-ensure confirm email + profiles (in case autofill happened after)
    email_val = profile.get("email") or os.environ.get("APPLY_EMAIL") or ""
    await _ensure_confirm_email(page, email_val)
    await _fill_profiles(page, cfg)

    # 4) Advance if needed and try once more to ensure fields
    for _ in range(2):
        moved = False
        for bsel in [
            "button:has-text('Continue')",
            "button:has-text('Next')",
            "button:has-text('Save and continue')",
        ]:
            try:
                btn = await page.query_selector(bsel)
                if btn:
                    await btn.click()
                    moved = True
                    break
            except Exception:
                continue
        if not moved:
            break
        try:
            await page.wait_for_load_state("domcontentloaded", timeout=6000)
        except Exception:
            pass
        await _resume_first(page, files.get("resume"))
        await _ensure_confirm_email(page, email_val)
        await _fill_profiles(page, cfg)

