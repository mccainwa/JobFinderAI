from __future__ import annotations

from typing import Dict, Any, Optional


async def _fill_by_label(pf, label_text: str, value: Optional[str]) -> bool:
    if not value:
        return False
    try:
        lab = await pf.query_selector(f"label:has-text('{label_text}')")
        if lab:
            for_id = await lab.get_attribute("for")
            if for_id:
                el = await pf.query_selector(f"#{for_id}")
                if el:
                    try:
                        await el.fill(value)
                        return True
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
                                value,
                            )
                            return True
                        except Exception:
                            pass
        # fallback by accessible label (Playwright locator)
        try:
            loc = pf.get_by_label(label_text)
            await loc.fill(value)
            return True
        except Exception:
            pass
        # fallback by placeholder first word
        try:
            el = await pf.query_selector(f"input[placeholder*='{label_text.split()[0]}']")
            if el:
                await el.fill(value)
                return True
        except Exception:
            pass
    except Exception:
        pass
    return False

def _split_first_last(full_name: str) -> tuple[str, str]:
    if not full_name:
        return "", ""
    tokens = [t for t in full_name.strip().split() if t]
    if not tokens:
        return "", ""
    suffixes = {"jr", "sr", "ii", "iii", "iv", "v"}
    while tokens and tokens[-1].rstrip('.').lower() in suffixes:
        tokens.pop()
    first = tokens[0]
    last = tokens[-1] if len(tokens) > 1 else ""
    return first, last

async def _ensure_input_value_by_label(pf, label_text: str, desired: Optional[str]) -> None:
    if not desired:
        return
    try:
        lab = await pf.query_selector(f"label:has-text('{label_text}')")
        el = None
        if lab:
            for_id = await lab.get_attribute("for")
            if for_id:
                el = await pf.query_selector(f"#{for_id}")
        if not el:
            try:
                el = pf.get_by_label(label_text)
            except Exception:
                pass
        if not el:
            return
        try:
            current = await el.input_value()
        except Exception:
            current = (await el.get_attribute("value")) or ""
        if current.strip() != desired.strip():
            try:
                await el.fill(desired)
            except Exception:
                await el.evaluate(
                    """
                    (node, val) => {
                      node.value = val;
                      node.dispatchEvent(new Event('input', { bubbles: true }));
                      node.dispatchEvent(new Event('change', { bubbles: true }));
                    }
                    """,
                    desired,
                )
    except Exception:
        pass


async def _fill_by_text_near_input(pf, text: str, value: Optional[str]) -> bool:
    if not value:
        return False
    try:
        node = await pf.query_selector(f"text={text}")
        if not node:
            return False
        el = await node.evaluate_handle(
            """
            (n) => {
              const p = n.closest('div, section, fieldset') || n.parentElement;
              if (!p) return null;
              return p.querySelector('input[type="text"], input:not([type])');
            }
            """
        )
        if el:
            try:
                await el.as_element().fill(value)
                return True
            except Exception:
                try:
                    await el.as_element().evaluate(
                        """
                        (node, val) => {
                          node.value = val;
                          node.dispatchEvent(new Event('input', { bubbles: true }));
                          node.dispatchEvent(new Event('change', { bubbles: true }));
                        }
                        """,
                        value,
                    )
                    return True
                except Exception:
                    return False
    except Exception:
        return False
    return False


async def _upload_resume(pf, resume_path: Optional[str]) -> bool:
    if not resume_path:
        return False
    # visible file input
    try:
        el = await pf.query_selector("input[type='file']")
        if el:
            try:
                await el.set_input_files(resume_path)
                return True
            except Exception:
                pass
    except Exception:
        pass
    # click upload button to reveal input
    for sel in ["button:has-text('Upload')", "text=Upload", "[role='button']:has-text('Upload')"]:
        try:
            btn = await pf.query_selector(sel)
            if btn:
                try:
                    await btn.click()
                except Exception:
                    pass
                # retry file input
                try:
                    el = await pf.query_selector("input[type='file']")
                    if el:
                        await el.set_input_files(resume_path)
                        return True
                except Exception:
                    continue
        except Exception:
            continue
    return False

async def _check_checkbox_by_name(pf, name: str) -> bool:
    # Try ARIA role first
    try:
        loc = pf.get_by_role("checkbox", name=name)
        if loc:
            await loc.check()
            return True
    except Exception:
        pass
    # Fallback: click the label text
    try:
        node = await pf.query_selector(f"text={name}")
        if node:
            try:
                await node.click()
                return True
            except Exception:
                # Click closest checkbox in the same container
                el = await node.evaluate_handle(
                    """
                    (n) => {
                      const p = n.closest('label, div, section, fieldset') || n.parentElement;
                      if (!p) return null;
                      return p.querySelector('input[type="checkbox"]');
                    }
                    """
                )
                if el:
                    try:
                        await el.as_element().check()
                        return True
                    except Exception:
                        try:
                            await el.as_element().click()
                            return True
                        except Exception:
                            pass
    except Exception:
        pass
    return False

async def _handle_pre_interview(pf, cfg: Dict[str, Any]) -> bool:
    """Handle simple Boostie pre-interview checkbox questions.
    Returns True if a known question was handled.
    """
    try:
        # detect the common question text
        q = await pf.query_selector("text=Pre-Interview Questions")
        if not q:
            return False
        # Work modes from config
        prefs = (cfg.get("preferences", {}) or {}).get("work_modes", []) or []
        wants_remote = any(str(w).lower().startswith("remote") for w in prefs)
        wants_hybrid = any(str(w).lower().startswith("hybrid") for w in prefs)
        wants_onsite = any(str(w).lower().startswith("on") for w in prefs)
        handled = False
        if wants_remote:
            handled = await _check_checkbox_by_name(pf, "Remote") or handled
        if wants_hybrid:
            handled = await _check_checkbox_by_name(pf, "Hybrid") or handled
        if wants_onsite:
            handled = await _check_checkbox_by_name(pf, "Onsite") or handled
        # If nothing selected, default to Remote
        if not handled:
            handled = await _check_checkbox_by_name(pf, "Remote")
        # Advance
        for sel in ["button:has-text('Next')", "button:has-text('Continue')", "button:has-text('Skip')"]:
            try:
                btn = await pf.query_selector(sel)
                if btn:
                    await btn.click()
                    break
            except Exception:
                continue
        return True
    except Exception:
        return False


async def fill(page, profile: Dict[str, Any], files: Dict[str, str], answers: Dict[str, str], cfg: Dict[str, Any], job: Dict[str, Any], resume_text: str) -> None:
    # Boostie application page (BridgeView etc.)
    pf = page
    p = profile or {}
    # First upload resume to trigger autofill
    await _upload_resume(pf, files.get("resume"))
    try:
        await pf.wait_for_timeout(1000)
    except Exception:
        pass

    # Fill basic fields
    first, last = _split_first_last((p.get("name") or "").strip())

    if not await _fill_by_label(pf, "First Name", first):
        await _fill_by_text_near_input(pf, "First Name", first)
    if not await _fill_by_label(pf, "Last Name", last):
        await _fill_by_text_near_input(pf, "Last Name", last)

    links = (cfg.get("profile", {}) or {}).get("links", {}) or {}
    linkedin = links.get("linkedin") or links.get("LinkedIn")
    if linkedin:
        if not await _fill_by_label(pf, "LinkedIn URL", linkedin):
            await _fill_by_text_near_input(pf, "LinkedIn URL", linkedin)

    # Ensure resume is attached again (some UIs mount input after first click)
    await _upload_resume(pf, files.get("resume"))

    # Fallback: fill by input order (First, Last, LinkedIn)
    try:
        inputs = await pf.query_selector_all("input[type='text']:not([readonly]):not([disabled])")
        idx = 0
        for el in inputs:
            try:
                ph = (await el.get_attribute("placeholder")) or ""
            except Exception:
                ph = ""
            # ignore email-like or search fields if present
            if "email" in ph.lower():
                continue
            val = None
            if idx == 0 and first:
                val = first
            elif idx == 1 and last:
                val = last
            elif idx == 2 and linkedin:
                val = linkedin
            else:
                idx += 1
                continue
            try:
                await el.fill(val)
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
                        val,
                    )
                except Exception:
                    pass
            idx += 1
            if idx >= 3:
                break
    except Exception:
        pass

    # Try next/continue
    for sel in ["button:has-text('Next')", "button:has-text('Continue')", "[type='submit']:has-text('Next')"]:
        try:
            btn = await pf.query_selector(sel)
            if btn:
                # Before leaving, correct any wrong autofill like suffix in Last Name
                await _ensure_input_value_by_label(pf, "First Name", first)
                await _ensure_input_value_by_label(pf, "Last Name", last)
                await btn.click()
                break
        except Exception:
            continue

    # Handle simple pre-interview checkboxes if present (Remote/Onsite/Hybrid)
    try:
        await pf.wait_for_load_state("domcontentloaded", timeout=6000)
    except Exception:
        pass
    # Attempt to handle a simple first questionnaire step
    await _handle_pre_interview(pf, cfg)

    # Try advancing a couple more steps if present
    for _ in range(2):
        advanced = False
        for sel in ["button:has-text('Next')", "button:has-text('Continue')", "button:has-text('Skip')"]:
            try:
                btn = await pf.query_selector(sel)
                if btn:
                    await btn.click()
                    advanced = True
                    break
            except Exception:
                continue
        if not advanced:
            break
        try:
            await pf.wait_for_load_state("domcontentloaded", timeout=4000)
        except Exception:
            pass
