
from config.settings import PMS_BASE_URL, ISSUE_FIELDS


def open_edit_page(page, issue_id):
    edit_url = f"{PMS_BASE_URL}/issues/{issue_id}/edit"
    page.goto(edit_url)
    page.wait_for_load_state("domcontentloaded")
    page.locator(ISSUE_FIELDS["status"]).wait_for(state="visible")


def verify_status(page, issue_id, expected_status):
    open_edit_page(page, issue_id)

    actual_status = page.locator(ISSUE_FIELDS["status"]).locator("option:checked").inner_text().strip()

    if actual_status != expected_status:
        raise Exception(f"Status verification failed for #{issue_id}. Expected: {expected_status}, Actual: {actual_status}")

    return True


def transition_status(page, issue_id, status, estimated_hours=None, done_ratio=None):
    print(f"\nTransitioning ticket #{issue_id} -> {status}")

    open_edit_page(page, issue_id)

    if estimated_hours is not None:
        hours = float(estimated_hours)
        formatted_hours = f"{int(hours)}:{int(round((hours % 1) * 60)):02d}"
        page.locator(ISSUE_FIELDS["estimated_hours"]).fill(formatted_hours)

    if done_ratio is not None:
        page.locator(ISSUE_FIELDS["done_ratio"]).select_option(label=f"{done_ratio} %")

    page.locator(ISSUE_FIELDS["status"]).select_option(label=status)

    page.get_by_role("button", name="Submit", exact=True).click()
    page.wait_for_load_state("domcontentloaded")

    verify_status(page, issue_id, status)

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
