
from config.settings import PMS_BASE_URL, ISSUE_FIELDS
from datetime import datetime

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from config.settings import PMS_BASE_URL, ISSUE_FIELDS


def open_edit_page(page, issue_id):
    page.goto(f"{PMS_BASE_URL}/issues/{issue_id}/edit")
    page.wait_for_load_state("domcontentloaded")
    page.locator(ISSUE_FIELDS["status"]).wait_for(state="visible")

def transition_status(
    page,
    issue_id,
    status,
    estimated_hours=None,
    due_date=None,
    done_ratio=None
):
    print(f"\nTransitioning ticket #{issue_id} -> {status}")

    open_edit_page(page, issue_id)

    if estimated_hours is not None:
        total_minutes = round(float(estimated_hours) * 60)
        hours, minutes = divmod(total_minutes, 60)
        formatted_hours = f"{hours}:{minutes:02d}"
        page.locator(ISSUE_FIELDS["estimated_hours"]).fill(formatted_hours)

    if due_date is not None:
        page.locator(ISSUE_FIELDS["due_date"]).fill(due_date)

    if done_ratio is not None:
        page.locator(ISSUE_FIELDS["done_ratio"]).select_option(
            label=f"{done_ratio} %"
        )

    page.locator(ISSUE_FIELDS["status"]).select_option(label=status)

    print("Selected status:", page.locator(ISSUE_FIELDS["status"])
          .locator("option:checked").inner_text().strip())

    try:
        with page.expect_navigation(wait_until="domcontentloaded", timeout=15000):
            page.get_by_role("button", name="Submit", exact=True).click()
    except PlaywrightTimeoutError:
        print("Form submission did not trigger navigation.")

    errors = page.locator(
        "#errorExplanation, .flash.error, .errorExplanation"
    ).all_inner_texts()

    if errors:
        raise Exception(f"PMS rejected the update: {' | '.join(errors)}")

    open_edit_page(page, issue_id)

    actual_status = (
        page.locator(ISSUE_FIELDS["status"])
        .locator("option:checked")
        .inner_text()
        .strip()
    )

    actual_estimate = page.locator(
        ISSUE_FIELDS["estimated_hours"]
    ).input_value()

    actual_due_date = page.locator(
        ISSUE_FIELDS["due_date"]
    ).input_value()

    print("Expected status:", status)
    print("Actual status:", actual_status)
    print("Saved estimated time:", actual_estimate)
    print("Saved due date:", actual_due_date)

    if actual_status != status:
        raise Exception(
            f"Status verification failed. Expected: {status}, Actual: {actual_status}"
        )

    if due_date is not None:
        expected_date = due_date

        if actual_due_date != expected_date:
            raise Exception(
                f"Due date verification failed. Expected: {expected_date}, "
                f"Actual: {actual_due_date}"
            )

    print(f"Successfully saved and verified: {status}")


def update_status(page, issue_id, status):
    transition_status(page, issue_id, status)


def log_spent_time(page, issue_id, hours):
    if hours is None:
        return

    print(f"\nLogging spent time: {hours} hours")

    open_edit_page(page, issue_id)

    time_entry = page.locator("#new_time_entry")

    if time_entry.count() == 0:
        raise Exception("Time logging form #new_time_entry was not found.")

    hours_field = time_entry.locator('[name="time_entry[hours]"]')
    hours_field.fill(str(hours))

    time_entry.get_by_role("button", name="Create", exact=True).click()
    page.wait_for_load_state("domcontentloaded")

    print("Spent time submitted.")
