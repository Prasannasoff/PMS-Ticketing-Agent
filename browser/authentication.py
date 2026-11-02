from config.settings import (
    PMS_BASE_URL,
    PMS_USERNAME,
    PMS_PASSWORD,
    ISSUES_URL
)


def is_authenticated(page):
    """
    Check whether the current PMS browser session is valid.
    """

    # Always try accessing the Issues page first
    page.goto(ISSUES_URL)

    page.wait_for_load_state("domcontentloaded")

    # PMS redirects unauthenticated users to the login page
    if "/login" in page.url:
        return False

    # Additional check for the login form
    if page.locator("#username").count() > 0:
        return False

    return True


def login(page):
    """
    Authenticate only when the existing session is invalid.
    """

    page.goto(f"{PMS_BASE_URL}/login")

    page.locator("#username").wait_for(state="visible")

    page.locator("#username").fill(PMS_USERNAME)
    page.locator("#password").fill(PMS_PASSWORD)

    page.locator('input[type="submit"]').first.click()

    # Wait until PMS redirects after successful login
    try:
        page.wait_for_url(
            lambda url: "/login" not in str(url),
            timeout=15000
        )
    except Exception:
        raise Exception("PMS authentication failed. Check credentials.")

    print("Successfully logged into PMS")

    # Return to Issues page
    page.goto(ISSUES_URL)
    page.wait_for_load_state("domcontentloaded")

    if not is_authenticated(page):
        raise Exception("Authentication failed. Session is still invalid.")