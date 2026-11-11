
from config.settings import (
    CURRENT_SPRINT_ID,
    STATUS_PIPELINE,
    STATUS_ALIASES
)
from browser.issue_updater import (
    open_edit_page,
    log_spent_time
)

from config.settings import (
    STATUS_PIPELINE,
    ISSUE_FIELDS
)

from config.settings import STATUS_PIPELINE


from browser.issue_creator import create_ticket


def transition_status(
    page,
    issue_id,
    status,
    estimated_hours=None,
    done_ratio=None
):

    print(f"\nTransitioning ticket #{issue_id} -> {status}")

    open_edit_page(page, issue_id)

    # Fill mandatory values before saving the new status.
    # This is important when estimated time becomes mandatory
    # upon entering development.
    if estimated_hours is not None:

        hours = float(estimated_hours)

        formatted_hours = f"{int(hours)}:{int(round((hours % 1) * 60)):02d}"

        page.locator(
    ISSUE_FIELDS["estimated_hours"]
).fill(formatted_hours)

    if done_ratio is not None:

        page.locator(
            ISSUE_FIELDS["done_ratio"]
        ).select_option(
            label=f"{done_ratio} %"
        )

    page.locator(
        ISSUE_FIELDS["status"]
    ).select_option(label=status)

    page.get_by_role(
        "button",
        name="Submit",
        exact=True
    ).click()

    page.wait_for_load_state("domcontentloaded")

    # Reopen the ticket and verify its actual status.
    open_edit_page(page, issue_id)

    actual_status = page.locator(
        ISSUE_FIELDS["status"]
    ).locator("option:checked").inner_text().strip()

    if actual_status != status:

        raise Exception(
            f"Ticket #{issue_id} transition failed. "
            f"Expected {status}, got {actual_status}"
        )

    print(f"Successfully saved and verified: {status}")


def execute_status_pipeline(page, issue_id, ticket):

    target_status = ticket["target_status"]

    if target_status not in STATUS_PIPELINE:

        raise ValueError(
            f"Unsupported target status: {target_status}"
        )

    target_index = STATUS_PIPELINE.index(target_status)

    pipeline = STATUS_PIPELINE[1:target_index + 1]

    for status in pipeline:

        estimated_hours = None
        done_ratio = None

        if status == "Develop In Progress":

            estimated_hours = ticket.get(
                "estimated_hours"
            )

        if status == "Closed":

            done_ratio = 100

        transition_status(
            page=page,
            issue_id=issue_id,
            status=status,
            estimated_hours=estimated_hours,
            done_ratio=done_ratio
        )

        # Log time after entering Testing In-progress.
        # This operation is separate from the status update.
        if status == "Testing In-progress":

            log_spent_time(
                page,
                issue_id,
                ticket.get("spent_hours")
            )

    print(
        f"\nTicket #{issue_id} successfully processed "
        f"up to {target_status}."
    )



def create_and_process_ticket(page, ticket):

    # Convert the Pydantic model to a dictionary
    ticket_data = ticket.model_dump()

    # Add configured defaults
    ticket_data["tracker"] = "Task"
    ticket_data["status"] = "Open / New"
    ticket_data["priority"] = "High"
    ticket_data["assignee"] = "<< me >>"

    ticket_data["client"] = "Generic"
    ticket_data["layer"] = "Backend"
    ticket_data["product"] = "Generic"

    ticket_data["target_version_id"] = CURRENT_SPRINT_ID
    # ------------------------------------------------
    # STEP 1: Create ticket
    # ------------------------------------------------

    created_ticket = create_ticket(
        page,
        ticket_data
    )

    issue_id = created_ticket["id"]

    print(f"\nCreated ticket: #{issue_id}")

    # ------------------------------------------------
    # STEP 2: Execute status pipeline
    # ------------------------------------------------

    execute_status_pipeline(
        page,
        issue_id,
        ticket_data
    )

    return {
        "id": issue_id,
        "url": created_ticket["url"],
        "subject": ticket_data["subject"],
        "final_status": ticket_data["target_status"]
    }

def validate_ticket(ticket):

    if (
        ticket.target_status in STATUS_PIPELINE[1:]
        and ticket.estimated_hours is None
    ):
        raise ValueError(
            "Estimated time is mandatory when moving "
            "the ticket to Develop In Progress. "
            "Please provide the estimated hours."
        )