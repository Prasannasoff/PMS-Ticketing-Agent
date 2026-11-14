from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from config.settings import NEW_ISSUE_URL
from browser.form_helpers import (fill_standard_ticket_fields)


def create_pms_ticket(page, ticket):

    print("\nOpening New Issue form...")

    page.goto(NEW_ISSUE_URL)

    page.wait_for_load_state("domcontentloaded")

    page.locator("#issue_subject").wait_for(
        state="visible"
    )

    # Fill default and requested values
    fill_standard_ticket_fields(
        page,
        ticket
    )

    print("Ticket form populated.")

    # Submit ticket
    page.get_by_role(
        "button",
        name="Create",
        exact=True
    ).click()

    # Wait for the created issue page
    try:

        page.wait_for_url(
            "**/issues/**",
            timeout=15000
        )

    except PlaywrightTimeoutError:

        # A validation error or unexpected response may have occurred
        error_messages = page.locator(
            ".errorExplanation, .flash.error"
        )

        if error_messages.count() > 0:

            raise Exception(
                "Ticket creation failed: "
                + error_messages.first.inner_text()
            )

        raise Exception(
            "Could not confirm ticket creation. "
            "Check the PMS page before retrying."
        )

    # Extract ticket ID from the resulting URL
    issue_id = page.url.rstrip("/").split("/")[-1]

    if not issue_id.isdigit():

        raise Exception(
            f"Could not identify the created ticket ID: {page.url}"
        )

    print(f"Ticket created successfully: #{issue_id}")

    return {
        "id": issue_id,
        "url": page.url,
        "subject": ticket["subject"]
    }