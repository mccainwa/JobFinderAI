from __future__ import annotations

from typing import Dict, Any, Optional
import os
from generate.cover_letter import draft_cover_letter


async def _candidate_root(page):
    # SmartRecruiters often renders inside an iframe or shadow root.
    # Try to find a frame with oneclick/apply content; otherwise return page.
    try:
        for f in page.frames:
            u = (f.url or "").lower()
            if "smartrecruiters" in u or "oneclick" in u or "apply" in u:
                # quick probe for form controls
                try:
                    if await f.query_selector("input, textarea, select"):
                        return f
                except Exception:
                    continue
    except Exception:
        pass
    return page


async def _click_first(page_or_frame, selectors: list[str]) -> bool:
    for sel in selectors:
        try:
            el = await page_or_frame.query_selector(sel)
            if el:
                await el.click()
                return True
        except Exception:
            continue
    return False


async def _fill_if_present(pf, selector: str, value: Optional[str]) -> bool:
    if not value:
        return False
    try:
        el = await pf.query_selector(selector)
        if el:
            await el.fill(value)
            return True
    except Exception:
        return False
    return False


async def _set_file_if_present(pf, selector: str, path: Optional[str]) -> bool:
    if not path:
        return False
    try:
        el = await pf.query_selector(selector)
        if el:
            await el.set_input_files(path)
            return True
    except Exception:
        return False
    return False

def _split_first_last(full_name: str) -> tuple[str, str]:
    if not full_name:
        return "", ""
    tokens = [t for t in full_name.strip().split() if t]
    if not tokens:
        return "", ""
    suffixes = {"jr", "sr", "ii", "iii", "iv", "v"}
    # Remove trailing suffix tokens
    while tokens and tokens[-1].rstrip('.').lower() in suffixes:
        tokens.pop()
    first = tokens[0]
    last = tokens[-1] if len(tokens) > 1 else ""
    return first, last

async def _fill_by_text_near_input(pf, texts: list[str], value: Optional[str]) -> bool:
    if not value:
        return False
    # Find any element containing text and fill nearest input/textarea under same container
    try:
        for t in texts:
            handle = await pf.query_selector(f"text={t}")
            if not handle:
                continue
            try:
                el = await handle.evaluate_handle(
                    """
                    (node) => {
                      const parent = node.closest('div, section, fieldset') || node.parentElement;
                      if (!parent) return null;
                      return parent.querySelector('input, textarea');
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
                            pass
            except Exception:
                continue
    except Exception:
        pass
    return False

async def _fill_by_label_contains(pf, keywords: list[str], value: Optional[str]) -> bool:
    if not value:
        return False
    # Try to find a <label> whose text contains any keyword, then fill the associated input
    try:
        labels = await pf.query_selector_all("label")
        for lab in labels:
            try:
                text = await lab.inner_text()
            except Exception:
                continue
            low = (text or "").strip().lower()
            if not low:
                continue
            if any(kw.lower() in low for kw in keywords):
                try:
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
                    # Fallback: nearest input/textarea under same container
                    el = await lab.evaluate_handle(
                        """
                        (node) => {
                          const parent = node.closest('div, section, fieldset') || node.parentElement;
                          if (!parent) return null;
                          return parent.querySelector('input, textarea');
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
                                pass
                except Exception:
                    continue
    except Exception:
        pass
    return False


async def _fill_confirm_email(pf, email: Optional[str]) -> bool:
    if not email:
        return False
    # Direct selectors first
    conf_sels = [
        "input[type='email'][name*='confirm']",
        "input[type='email'][id*='confirm']",
        "input[name*='emailConfirm']",
        "input[id*='emailConfirm']",
        "input[name*='email2']",
        "input[id*='email2']",
        "input[placeholder*='Confirm'][type='email']",
    ]
    for sel in conf_sels:
        try:
            el = await pf.query_selector(sel)
            if el:
                await el.fill(email)
                return True
        except Exception:
            continue
    # Label-driven fallback
    ok = await _fill_by_label_contains(pf, ["confirm your email", "confirm email", "re-enter email", "email confirmation"], email)
    if ok:
        return True
    # Heuristic scan: look through all inputs
    try:
        ins = await pf.query_selector_all("input[type='email'], input[type='text'], input:not([type])")
        for el in ins:
            try:
                name = (await el.get_attribute("name")) or ""
                id_ = (await el.get_attribute("id")) or ""
                ph = (await el.get_attribute("placeholder")) or ""
                al = (await el.get_attribute("aria-label")) or ""
                s = (name + " " + id_ + " " + ph + " " + al).lower()
                if ("confirm" in s or "confirmation" in s or "re-enter" in s) and ("email" in s or "e-mail" in s):
                    await el.fill(email)
                    return True
            except Exception:
                continue
    except Exception:
        pass
    return False


async def _fill_profiles(pf, cfg: Dict[str, Any]) -> None:
    links = (cfg.get("profile", {}) or {}).get("links", {}) or {}
    linkedin = links.get("linkedin") or links.get("LinkedIn")
    github = links.get("github") or links.get("GitHub")
    website = links.get("website") or links.get("portfolio") or links.get("site")
    # Try by common name/id/placeholder, else via label search
    # LinkedIn
    if linkedin:
        ok = await _fill_if_present(pf, "input[name*='linkedin'], input[id*='linkedin'], input[placeholder*='LinkedIn'], input[aria-label*='LinkedIn']", linkedin)
        if not ok:
            ok = await _fill_by_label_contains(pf, ["linkedin", "linked in"], linkedin)
        if not ok:
            # heuristic scan
            try:
                ins = await pf.query_selector_all("input[type='url'], input[type='text'], input:not([type])")
                for el in ins:
                    name = (await el.get_attribute("name")) or ""
                    id_ = (await el.get_attribute("id")) or ""
                    ph = (await el.get_attribute("placeholder")) or ""
                    al = (await el.get_attribute("aria-label")) or ""
                    s = (name + " " + id_ + " " + ph + " " + al).lower()
                    if "linkedin" in s:
                        try:
                            await el.fill(linkedin)
                            break
                        except Exception:
                            continue
            except Exception:
                pass
        if not ok:
            await _fill_by_text_near_input(pf, ["LinkedIn"], linkedin)
    # GitHub
    if github:
        ok = await _fill_if_present(pf, "input[name*='github'], input[id*='github'], input[placeholder*='GitHub'], input[aria-label*='GitHub']", github)
        if not ok:
            ok = await _fill_by_label_contains(pf, ["github", "git hub"], github)
        if not ok:
            try:
                ins = await pf.query_selector_all("input[type='url'], input[type='text'], input:not([type])")
                for el in ins:
                    name = (await el.get_attribute("name")) or ""
                    id_ = (await el.get_attribute("id")) or ""
                    ph = (await el.get_attribute("placeholder")) or ""
                    al = (await el.get_attribute("aria-label")) or ""
                    s = (name + " " + id_ + " " + ph + " " + al).lower()
                    if "github" in s:
                        try:
                            await el.fill(github)
                            break
                        except Exception:
                            continue
            except Exception:
                pass
        if not ok:
            await _fill_by_text_near_input(pf, ["GitHub"], github)
    # Website / Portfolio
    if website:
        ok = await _fill_if_present(pf, "input[name*='website'], input[id*='website'], input[placeholder*='website'], input[name*='portfolio'], input[aria-label*='website']", website)
        if not ok:
            ok = await _fill_by_label_contains(pf, ["website", "portfolio", "personal site", "url"], website)
        if not ok:
            try:
                ins = await pf.query_selector_all("input[type='url'], input[type='text'], input:not([type])")
                for el in ins:
                    name = (await el.get_attribute("name")) or ""
                    id_ = (await el.get_attribute("id")) or ""
                    ph = (await el.get_attribute("placeholder")) or ""
                    al = (await el.get_attribute("aria-label")) or ""
                    s = (name + " " + id_ + " " + ph + " " + al).lower()
                    if any(k in s for k in ["website", "portfolio", "personal site", "url"]):
                        try:
                            await el.fill(website)
                            break
                        except Exception:
                            continue
            except Exception:
                pass
        if not ok:
            await _fill_by_text_near_input(pf, ["Website", "Portfolio"], website)


async def _get_input_value(el) -> str:
    try:
        return await el.input_value()
    except Exception:
        try:
            return (await el.get_attribute("value")) or ""
        except Exception:
            return ""


async def _ensure_input_value(pf, selectors: list[str], desired: Optional[str], case_sensitive: bool = False) -> bool:
    if not desired:
        return False
    for sel in selectors:
        try:
            el = await pf.query_selector(sel)
            if not el:
                continue
            current = await _get_input_value(el)
            mismatch = (current != desired) if case_sensitive else (current.strip().lower() != desired.strip().lower())
            if (not current) or mismatch:
                try:
                    await el.fill(desired)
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
                            desired,
                        )
                    except Exception:
                        continue
                return True
        except Exception:
            continue
    return False


async def _ensure_resume_uploaded(pf, resume_path: Optional[str]) -> bool:
    if not resume_path:
        return False
    # Try explicit resume inputs first
    if await _set_file_if_present(pf, "input#resume, input[name='resume'], input[id*='resume'], input[name*='resume']", resume_path):
        return True
    # Fallback: any file input on page
    try:
        fins = await pf.query_selector_all("input[type='file']")
        for el in fins:
            try:
                await el.set_input_files(resume_path)
                return True
            except Exception:
                continue
    except Exception:
        pass
    return False


async def _fill_experience_education(pf, resume_text: str) -> None:
    # Best-effort: find sections titled Experience/Education and fill nearby large text areas
    try:
        for heading in ["Experience", "Work Experience", "Employment", "Education", "Academic"]:
            node = await pf.query_selector(f"text={heading}")
            if not node:
                continue
            area = await node.evaluate_handle(
                """
                (n) => {
                  const p = n.closest('section, form, div') || n.parentElement;
                  if (!p) return null;
                  return p.querySelector('textarea, [contenteditable=\"true\"]');
                }
                """
            )
            if not area:
                continue
            try:
                el = area.as_element()
                try:
                    await el.fill(resume_text[:1200])
                except Exception:
                    await el.evaluate(
                        """
                        (node, val) => {
                          if (node.isContentEditable) node.innerText = val; else node.value = val;
                          node.dispatchEvent(new Event('input', { bubbles: true }));
                          node.dispatchEvent(new Event('change', { bubbles: true }));
                        }
                        """,
                        resume_text[:1200],
                    )
            except Exception:
                continue
    except Exception:
        pass


async def _ensure_resume_uploaded(pf, resume_path: Optional[str]) -> bool:
    if not resume_path:
        return False
    # Try explicit resume inputs
    if await _set_file_if_present(pf, "input#resume, input[name='resume'], input[id*='resume'], input[name*='resume']", resume_path):
        return True
    # Fallback: any file input on page
    try:
        fins = await pf.query_selector_all("input[type='file']")
        for el in fins:
            try:
                await el.set_input_files(resume_path)
                return True
            except Exception:
                continue
    except Exception:
        pass
    return False


async def _fill_experience_education(pf, resume_text: str) -> None:
    # Best-effort: find sections titled Experience/Education and fill nearby large text areas
    try:
        for heading in ["Experience", "Work Experience", "Employment", "Education", "Academic"]:
            node = await pf.query_selector(f"text={heading}")
            if not node:
                continue
            area = await node.evaluate_handle(
                """
                (n) => {
                  const p = n.closest('section, form, div') || n.parentElement;
                  if (!p) return null;
                  return p.querySelector('textarea, [contenteditable="true"]');
                }
                """
            )
            if not area:
                continue
            try:
                el = area.as_element()
                try:
                    await el.fill(resume_text.slice(0, 1200))
                except Exception:
                    await el.evaluate(
                        """
                        (node, val) => {
                          if (node.isContentEditable) node.innerText = val; else node.value = val;
                          node.dispatchEvent(new Event('input', { bubbles: true }));
                          node.dispatchEvent(new Event('change', { bubbles: true }));
                        }
                        """,
                        resume_text[:1200],
                    )
            except Exception:
                continue
    except Exception:
        pass


async def fill(page, profile: Dict[str, Any], files: Dict[str, str], answers: Dict[str, str], cfg: Dict[str, Any], job: Dict[str, Any], resume_text: str) -> None:
    pf = await _candidate_root(page)
    # Cookie/consent banners commonly block buttons
    await _click_first(
        pf,
        [
            "button:has-text('Accept')",
            "button:has-text('Accept all')",
            "button:has-text('I agree')",
        ],
    )
    # Wait for apply container
    try:
        await pf.wait_for_selector("form, [data-qa='apply-form'], input, button", timeout=15000)
    except Exception:
        pass

    # Sometimes a start/apply button is required to expose the form
    await _click_first(
        pf,
        [
            "button:has-text('Apply')",
            "button:has-text('Apply now')",
            "button:has-text('Start application')",
            "button[data-qa='apply-button']",
        ],
    )

    p = profile or {}
    first, last = _split_first_last(p.get("name") or "")

    # Common personal fields
    # First/Last name with label fallbacks
    if not await _fill_if_present(pf, "input[name='firstName'], input[id*='firstName']", first):
        await _fill_by_label_contains(pf, ["first name"], first)
    if not await _fill_if_present(pf, "input[name='lastName'], input[id*='lastName']", last):
        await _fill_by_label_contains(pf, ["last name", "surname", "family name"], last)
    # Primary email
    email_val = p.get("email") or os.environ.get("APPLY_EMAIL") or ""
    await _fill_if_present(pf, "input[type='email'], input[name='email'], input[id*='email']", email_val)
    await _fill_if_present(pf, "input[type='tel'], input[name*='phone']", p.get("phone"))
    await _fill_if_present(pf, "input[name*='location'], input[id*='location']", p.get("location"))
    await _fill_confirm_email(pf, email_val)
    await _fill_profiles(pf, cfg)

    # Resume upload (main resume) and cover letter upload if available
    resume_path = files.get("resume")
    cover_path = files.get("cover")
    # Prefer explicit resume inputs
    uploaded_resume = await _set_file_if_present(pf, "input#resume, input[name='resume'], input[id*='resume'], input[name*='resume']", resume_path)
    if not uploaded_resume:
        # Fallback to first file input
        uploaded_resume = await _set_file_if_present(pf, "input[type='file']", resume_path)
    # Cover letter inputs
    if cover_path:
        cover_ok = await _set_file_if_present(pf, "input[id*='cover'], input[name*='cover'], input[id*='coverletter'], input[name*='coverletter']", cover_path)
        if not cover_ok:
            # If there are multiple file inputs, try the second one for cover
            try:
                fins = await pf.query_selector_all("input[type='file']")
                if len(fins) > 1:
                    try:
                        await fins[1].set_input_files(cover_path)
                    except Exception:
                        pass
            except Exception:
                pass

    # Message/Cover Letter textarea – generate a full tailored letter
    try:
        provider = (cfg.get("ai", {}) or {}).get("provider", "ollama")
        model = (cfg.get("ai", {}) or {}).get("model", "llama3")
        api_env = (cfg.get("ai", {}) or {}).get("openai_api_key_env", "OPENAI_API_KEY")
        jd_text = (job or {}).get("jd_text", "")
        cl_text = await draft_cover_letter(
            resume_text or "",
            jd_text or "",
            cfg.get("profile", {}) or {},
            provider,
            model,
            api_env,
            company=(job or {}).get("company"),
            role=(job or {}).get("title"),
        )
        # Replace any leftover placeholders
        try:
            comp = (job or {}).get("company") or ""
            rol = (job or {}).get("title") or ""
            if comp:
                cl_text = cl_text.replace("[Company]", comp).replace("{{company}}", comp)
            if rol:
                cl_text = cl_text.replace("[Role]", rol).replace("{{role}}", rol)
        except Exception:
            pass
        # Prefer textareas that look like a message to hiring team / cover letter
        ta_sels = [
            "textarea[name*='message']",
            "textarea[id*='message']",
            "textarea[placeholder*='Message']",
            "textarea[name*='cover']",
            "textarea[id*='cover']",
            "textarea[aria-label*='message']",
            "textarea[aria-label*='cover']",
            "textarea",
        ]
        for sel in ta_sels:
            try:
                ta = await pf.query_selector(sel)
                if ta:
                    await ta.fill((cl_text or "").strip()[:5000])
                    break
            except Exception:
                continue
    except Exception:
        pass

    # Privacy/consent checkboxes
    try:
        cbs = await pf.query_selector_all("input[type='checkbox']")
        for cb in cbs[:3]:
            try:
                await cb.set_checked(True)
            except Exception:
                continue
    except Exception:
        pass

    # Select dropdowns: pick first non-placeholder option for required selects
    try:
        selects = await pf.query_selector_all("select")
        for s in selects:
            try:
                await s.select_option(index=1)
            except Exception:
                continue
    except Exception:
        pass

    # Advance through steps, and on each step try to fill confirm email and profiles again
    for _ in range(3):
        moved = await _click_first(
            pf,
            [
                "button:has-text('Continue')",
                "button:has-text('Next')",
                "button:has-text('Save and continue')",
            ],
        )
        if not moved:
            break
        try:
            await pf.wait_for_selector("input, textarea, select, button", timeout=8000)
        except Exception:
            pass
        # Frame may change after navigation
        try:
            pf = await _candidate_root(page)
            await _fill_confirm_email(pf, email_val)
            await _fill_profiles(pf, cfg)
            await _ensure_resume_uploaded(pf, resume_path)
            await _fill_experience_education(pf, resume_text or "")
        except Exception:
            pass

    # Try final submit if visible (autofill.py will also attempt a submit)
    await _click_first(
        pf,
        [
            "button:has-text('Submit')",
            "button:has-text('Apply')",
            "button[type='submit']",
        ],
    )
