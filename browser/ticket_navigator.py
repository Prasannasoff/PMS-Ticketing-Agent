from urllib.parse import urlencode

from config.settings import (
    ISSUES_URL,
    DEFAULT_FILTERS
)


# Columns to retrieve from PMS
ISSUE_COLUMNS = [
    "tracker",
    "status",
    "priority",
    "subject",
    "assigned_to",
    "created_on",
    "updated_on",
    "fixed_version",
    "parent",
    "estimated_hours",
    "estimated_remaining_hours",
    "spent_hours",
    "total_spent_hours",
    "total_estimated_hours",
    "done_ratio"
]


def navigate_to_tickets(page):

    params = [
        ("set_filter", "1"),
        ("sort", "id:desc"),

        ("f[]", "assigned_to_id"),
        ("op[assigned_to_id]", "="),
        ("v[assigned_to_id][]", DEFAULT_FILTERS["assigned_to_id"]),

        ("f[]", "fixed_version_id"),
        ("op[fixed_version_id]", "="),
        ("v[fixed_version_id][]", DEFAULT_FILTERS["fixed_version_id"]),
    ]

    # Configure the issue table columns
    for column in ISSUE_COLUMNS:
        params.append(("c[]", column))

    query_string = urlencode(params)

    filtered_url = f"{ISSUES_URL}?{query_string}"

    page.goto(filtered_url)

    page.wait_for_load_state("domcontentloaded")

    # Wait until issue table is available
    page.locator("table.issues").wait_for(state="visible")

    print("Navigated to filtered Issues page")

    return page


def get_cell_value(row, column):

    cell = row.locator(f"td.{column}")

    if cell.count() == 0:
        return None

    return cell.first.inner_text().strip() or None


def extract_tickets(page):

    rows = page.locator("table.issues tbody tr.issue")

    issues = []

    for index in range(rows.count()):

        row = rows.nth(index)

        # Extract issue ID and URL
        id_cell = row.locator("td.id")

        issue_id = id_cell.inner_text().strip()

        issue_link = id_cell.locator("a")

        issue_url = None

        if issue_link.count() > 0:
            issue_url = issue_link.first.get_attribute("href")

        issue = {
            "id": issue_id,
            "url": issue_url,
            "tracker": get_cell_value(row, "tracker"),
            "status": get_cell_value(row, "status"),
            "priority": get_cell_value(row, "priority"),
            "subject": get_cell_value(row, "subject"),
            "assignee": get_cell_value(row, "assigned_to"),
            "created_at": get_cell_value(row, "created_on"),
            "updated_at": get_cell_value(row, "updated_on"),
            "target_version": get_cell_value(row, "fixed_version"),
            "parent_task": get_cell_value(row, "parent"),

            # Progress and time tracking
            "estimated_hours": get_cell_value(row, "estimated_hours"),
            "remaining_hours": get_cell_value(row, "estimated_remaining_hours"),
            "spent_hours": get_cell_value(row, "spent_hours"),
            "total_spent_hours": get_cell_value(row, "total_spent_hours"),
            "total_estimated_hours": get_cell_value(row, "total_estimated_hours"),
            "done_ratio": get_cell_value(row, "done_ratio")
        }

        issues.append(issue)

    print(f"Total issues extracted: {len(issues)}")

    return issues