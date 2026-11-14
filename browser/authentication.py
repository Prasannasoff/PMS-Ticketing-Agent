
from config.settings import (
    PMS_BASE_URL,
    PMS_USERNAME,
    PMS_PASSWORD,
    ISSUES_URL
)


def is_authenticated(page):

    page.goto(ISSUES_URL)

    page.wait_for_load_state("domcontentloaded")

    if "/login" in page.url:
        return False

    if page.locator("#username").count() > 0:
        return False

    return True


def login(page):

    page.goto(f"{PMS_BASE_URL}/login")

    page.locator("#username").wait_for(
        state="visible"
    )

    page.locator("#username").fill(PMS_USERNAME)
    page.locator("#password").fill(PMS_PASSWORD)

    page.locator(
        'input[type="submit"]'
    ).first.click()

    try:

        page.wait_for_url(
            lambda url: "/login" not in str(url),
            timeout=15000
        )

    except Exception:

        raise Exception(
            "PMS authentication failed. Check credentials."
        )

    page.goto(ISSUES_URL)

    page.wait_for_load_state("domcontentloaded")

    if "/login" in page.url:

        raise Exception(
            "Authentication failed. Session is still invalid."
        )

    print("Successfully logged into PMS")
