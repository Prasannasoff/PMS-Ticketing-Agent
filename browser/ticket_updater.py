
import re
import time

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from config.settings import (
    PMS_BASE_URL,
    ISSUE_FIELDS,
    STATUS_ALIASES
)


def print_timing(label, started):
    print(
        f"[TIMING] {label}: "
        f"{time.perf_counter() - started:.2f}s"
    )


def normalize_status(status):
    if not status:
        return status

    key = re.sub(
        r"\s*/\s*",
        "/",
        status.strip().lower()
    )

    return STATUS_ALIASES.get(key, status.strip())


def open_ticket_page(page, issue_id):
    started = time.perf_counter()

    page.goto(
        f"{PMS_BASE_URL}/issues/{issue_id}",
        wait_until="domcontentloaded"
    )

    page.locator("#content").wait_for(state="visible")

    print_timing("Navigate to ticket display page", started)


def open_edit_page(page, issue_id):
    started = time.perf_counter()

    page.goto(
        f"{PMS_BASE_URL}/issues/{issue_id}/edit",
        wait_until="domcontentloaded"
    )

    page.locator(
        ISSUE_FIELDS["status"]
    ).wait_for(state="visible")

    print_timing("Navigate to ticket edit page", started)


def format_hours(hours):
    total_minutes = round(float(hours) * 60)
    whole_hours, minutes = divmod(total_minutes, 60)

    return f"{whole_hours}:{minutes:02d}"


def parse_hours(value):
    if value is None or str(value).strip() == "":
        return None

    value = str(value).strip()

    if ":" in value:
        hours, minutes = value.split(":", 1)
        return float(hours) + float(minutes) / 60

    return float(value)


def get_existing_spent_hours(page):
    """
    Read existing spent time from the ticket display page.
    Returns None when no spent time is recorded.
    """

    started = time.perf_counter()

    content = page.locator("#content").inner_text()

    match = re.search(
        r"Spent time\s*:\s*([0-9]+(?::[0-9]{1,2})?)",
        content,
        re.IGNORECASE
    )

    result = parse_hours(match.group(1)) if match else None

    print_timing("Read existing spent time", started)

    return result


def transition_status(
    page,
    issue_id,
    status,
    estimated_hours=None,
    due_date=None,
    done_ratio=None,
    open_page=True
):
    started = time.perf_counter()

    print(f"\nTransitioning ticket #{issue_id} -> {status}")

    # Reuse the already-open edit page for the first transition.
    if open_page:
        open_edit_page(page, issue_id)

    if estimated_hours is not None:
        page.locator(
            ISSUE_FIELDS["estimated_hours"]
        ).fill(format_hours(estimated_hours))

    if due_date is not None:
        page.locator(
            ISSUE_FIELDS["due_date"]
        ).fill(due_date)

    if done_ratio is not None:
        page.locator(
            ISSUE_FIELDS["done_ratio"]
        ).select_option(label=f"{done_ratio} %")

    status_field = page.locator(ISSUE_FIELDS["status"])

    status_field.select_option(label=status)

    print(
        "Selected status:",
        status_field.locator("option:checked").inner_text().strip()
    )

    try:
        with page.expect_navigation(
            wait_until="domcontentloaded",
            timeout=15000
        ):
            page.get_by_role(
                "button",
                name="Submit",
                exact=True
            ).click()

    except PlaywrightTimeoutError:
        print("No navigation detected after status submission.")

    errors = page.locator(
        "#errorExplanation, .flash.error, .errorExplanation"
    ).all_inner_texts()

    if errors:
        raise Exception(
            f"PMS rejected the update: {' | '.join(errors)}"
        )

    print_timing(f"Submit status {status}", started)


def log_spent_time(page, issue_id, hours):
    if hours is None or hours <= 0:
        raise ValueError("A positive spent-time value is required.")

    started = time.perf_counter()

    print(f"\nLogging spent time: {hours} hours")

    open_ticket_page(page, issue_id)

    time_entry = page.locator("#new_time_entry")

    if time_entry.count() == 0:
        raise Exception(
            "Spent-time form was not found on the ticket page."
        )

    hours_field = time_entry.locator(
        '[name="time_entry[hours]"]'
    )

    hours_field.fill(format_hours(hours))

    try:
        with page.expect_navigation(
            wait_until="domcontentloaded",
            timeout=15000
        ):
            time_entry.get_by_role(
                "button",
                name="Create",
                exact=True
            ).click()

    except PlaywrightTimeoutError:
        print("No navigation detected after time submission.")

    errors = page.locator(
        "#errorExplanation, .flash.error, .errorExplanation"
    ).all_inner_texts()

    if errors:
        raise Exception(
            f"Spent-time logging failed: {' | '.join(errors)}"
        )

    print_timing("Submit spent-time entry", started)


def verify_ticket(page, issue_id, expected_status):
    started = time.perf_counter()

    # Open the ticket display page once after all changes.
    open_ticket_page(page, issue_id)

    # Reload to read the latest saved state.
    page.reload(wait_until="domcontentloaded")

    content = page.locator("#content").inner_text()

    status_match = re.search(
        r"(?im)^\s*Status\s*:\s*([^\n]+)",
        content
    )

    if not status_match:
        status_match = re.search(
            r"(?im)Status\s*:\s*([^\n]+)",
            content
        )

    if not status_match:
        raise Exception(
            "Could not verify the ticket status on its display page."
        )

    actual_status = normalize_status(
        status_match.group(1).strip()
    )

    expected_status = normalize_status(expected_status)

    if actual_status != expected_status:
        raise Exception(
            f"Status verification failed. "
            f"Expected: {expected_status}, Actual: {actual_status}"
        )

    print(f"Verified final status: {actual_status}")
    print_timing("Verify ticket", started)

    return {
        "verified": True,
        "final_status": actual_status,
        "ticket_url": page.url
    }
