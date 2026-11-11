
from config.settings import (
    ISSUE_FIELDS,
    CUSTOM_FIELD_SELECTORS
)


def fill_field(page, selector, value):

    if value is None:
        return

    page.locator(selector).fill(str(value))


def select_field(page, selector, label):

    if label is None:
        return

    page.locator(selector).select_option(
        label=label
    )


def select_custom_field(page, field_name, label):

    if not label:
        return

    selector = CUSTOM_FIELD_SELECTORS.get(field_name)

    if not selector:
        raise ValueError(
            f"Selector not configured for {field_name}"
        )

    page.locator(selector).select_option(
        label=label
    )


def fill_standard_ticket_fields(page, ticket):

    # Tracker
    select_field(
        page,
        ISSUE_FIELDS["tracker"],
        ticket.get("tracker", "Task")
    )

    # Subject
    fill_field(
        page,
        ISSUE_FIELDS["subject"],
        ticket.get("subject")
    )

    # Description
    fill_field(
        page,
        ISSUE_FIELDS["description"],
        ticket.get("description")
    )

    # Status
    select_field(
        page,
        ISSUE_FIELDS["status"],
        ticket.get("status", "Open / New")
    )

    # Priority
    select_field(
        page,
        ISSUE_FIELDS["priority"],
        ticket.get("priority", "High")
    )

    # Assignee
    select_field(
        page,
        ISSUE_FIELDS["assignee"],
        ticket.get("assignee", "<< me >>")
    )

    # Target version / Sprint
    if ticket.get("target_version_id"):

        page.locator(
            ISSUE_FIELDS["target_version"]
        ).select_option(
            value=str(ticket["target_version_id"])
        )

    elif ticket.get("target_version"):

        select_field(
            page,
            ISSUE_FIELDS["target_version"],
            ticket["target_version"]
        )

    # Client - multiple select
    select_custom_field(
        page,
        "client",
        ticket.get("client", "Generic")
    )

    # Layer - multiple select
    select_custom_field(
        page,
        "layer",
        ticket.get("layer", "Backend")
    )

    # Product - multiple select
    select_custom_field(
        page,
        "product",
        ticket.get("product", "Generic")
    )

    # IMPORTANT:
    # Do not modify Source or Environment.
    # PMS automatically applies their defaults.
