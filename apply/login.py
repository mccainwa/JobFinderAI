from __future__ import annotations

from typing import Callable, List, Optional


async def _type_if_present(page, selector: str, text: str) -> bool:
    try:
        el = await page.query_selector(selector)
        if el:
            await el.fill(text)
            return True
    except Exception:
        pass
    return False


async def _click_if_present(page, selector: str) -> bool:
    try:
        el = await page.query_selector(selector)
        if el:
            await el.click()
            return True
    except Exception:
        pass
    return False


async def _goto_if_link_text(page, texts: List[str]) -> bool:
    # Click a link or button with any of the given texts
    for t in texts:
        sel = f"a:has-text('{t}')"
        if await _click_if_present(page, sel):
            return True
        selb = f"button:has-text('{t}')"
        if await _click_if_present(page, selb):
            return True
    return False


async def _detect_logged_in(page) -> bool:
    # Heuristic: presence of sign-out or account area
    texts = ["Sign out", "Sign Out", "Log out", "Logout", "My Profile", "My Applications"]
    for t in texts:
        try:
            el = await page.query_selector(f"text={t}")
            if el:
                return True
        except Exception:
            continue
    # URL-based hints
    try:
        u = (page.url or "").lower()
        if any(s in u for s in ["/candidate/home", "/profile", "jobapplications"]):
            return True
    except Exception:
        pass
    return False


async def _fill_email_password(page, email: str, password: str) -> bool:
    email_selectors = [
        "input[type='email']",
        "input[name*='email']",
        "input[id*='email']",
        "input[aria-label*='Email']",
        "input[placeholder*='Email']",
        "input[name='username']",
        "input[id='username']",
    ]
    pwd_selectors = [
        "input[type='password']",
        "input[name*='password']",
        "input[id*='password']",
        "input[aria-label*='Password']",
        "input[placeholder*='Password']",
    ]
    for es in email_selectors:
        ok = await _type_if_present(page, es, email)
        if ok:
            break
    for ps in pwd_selectors:
        ok = await _type_if_present(page, ps, password)
        if ok:
            break
    # Click submit
    if await _click_if_present(page, "button[type='submit']"):
        return True
    # Fallback by text
    await _goto_if_link_text(page, ["Sign in", "Log in", "Login"])  # click buttons if present
    return True


async def login_or_register(
    page,
    email: str,
    passwords: List[str],
    progress: Optional[Callable[[str], None]] = None,
) -> bool:
    """Attempt login with any password; if fails, try to create a new account.

    Returns True if we believe the user is logged in or no login needed.
    """
    def log(msg: str):
        if progress:
            try:
                progress(msg)
            except Exception:
                pass

    # If already logged-in, skip
    try:
        if await _detect_logged_in(page):
            log("Detected logged-in session")
            return True
    except Exception:
        pass

    # Try to find sign-in entry points
    try:
        opened = await _goto_if_link_text(page, ["Sign in", "Log in", "Login"])
        if opened:
            log("Opened sign-in form")
    except Exception:
        pass

    # Try passwords
    for pw in passwords:
        try:
            log("Attempting login")
            await _fill_email_password(page, email, pw)
            try:
                await page.wait_for_load_state("domcontentloaded", timeout=6000)
            except Exception:
                pass
            # If login succeeded, detect profile or loss of login form
            if await _detect_logged_in(page):
                log("Login succeeded")
                return True
            # Look for errors; if present continue to next pw
            err_texts = ["incorrect", "invalid", "try again", "do not match", "not recognized"]
            body = (await page.content()) if hasattr(page, "content") else ""
            if any(t in (body or "").lower() for t in err_texts):
                continue
        except Exception:
            continue

    # Try registration flow
    try:
        opened = await _goto_if_link_text(page, ["Create account", "Create Account", "Register", "Sign up", "New user"])
        if opened:
            log("Opened registration form")
            pw = passwords[0] if passwords else ""
            if pw:
                # Fill email/password/confirm if exists
                await _type_if_present(page, "input[type='email']", email)
                await _type_if_present(page, "input[name*='email']", email)
                await _type_if_present(page, "input[id*='email']", email)
                await _type_if_present(page, "input[type='password']", pw)
                await _type_if_present(page, "input[name*='password']", pw)
                await _type_if_present(page, "input[id*='password']", pw)
                # confirm
                await _type_if_present(page, "input[name*='confirm']", pw)
                await _type_if_present(page, "input[id*='confirm']", pw)
                # accept terms if any
                await _click_if_present(page, "input[type='checkbox']")
                # submit
                if await _click_if_present(page, "button[type='submit']"):
                    try:
                        await page.wait_for_load_state("domcontentloaded", timeout=8000)
                    except Exception:
                        pass
                    if await _detect_logged_in(page):
                        log("Registration succeeded")
                        return True
    except Exception:
        pass

    # Not strictly required for all sites; proceed even if not logged-in
    log("Proceeding without confirmed login")
    return False

