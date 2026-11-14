
import json
import time

from datetime import datetime
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field, ConfigDict
from langchain_core.tools import StructuredTool

from config.settings import STATUS_PIPELINE, ISSUE_FIELDS

from browser.ticket_updater import (
    open_ticket_page,
    open_edit_page,
    transition_status,
    log_spent_time,
    verify_ticket,
    parse_hours,
    get_existing_spent_hours,
    normalize_status
)


class UpdateTicketInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    issue_id: str
    target_status: str
    estimated_hours: float | None = Field(default=None)
    spent_hours: float | None = Field(default=None)
    due_date: str = ""


def update_ticket_tool(browser_session):

    def update_on_page(
        page,
        issue_id,
        target_status,
        estimated_hours,
        spent_hours,
        due_date
    ):
        total_start = time.perf_counter()

        def timing(label, started):
            print(
                f"[TIMING] {label}: "
                f"{time.perf_counter() - started:.2f}s"
            )

        if not issue_id.isdigit():
            return json.dumps({
                "success": False,
                "error": "Invalid ticket ID"
            })

        target_status = normalize_status(target_status)

        if target_status not in STATUS_PIPELINE:
            return json.dumps({
                "success": False,
                "error": "Unsupported target status"
            })

        # Open ticket display page and read existing spent time.
        started = time.perf_counter()

        open_ticket_page(page, issue_id)
        existing_spent_hours = get_existing_spent_hours(page)

        timing("Open ticket and read spent time", started)

        # Open edit page once to read current status and existing fields.
        started = time.perf_counter()

        open_edit_page(page, issue_id)

        current_status = normalize_status(
            page.locator(ISSUE_FIELDS["status"])
            .locator("option:checked")
            .inner_text()
            .strip()
        )

        existing_estimate = page.locator(
            ISSUE_FIELDS["estimated_hours"]
        ).input_value()

        existing_due_date = page.locator(
            ISSUE_FIELDS["due_date"]
        ).input_value()

        timing("Open edit page and read fields", started)

        # Reuse existing estimated hours when not supplied.
        if estimated_hours is None:
            estimated_hours = parse_hours(existing_estimate)
        else:
            estimated_hours = parse_hours(estimated_hours)

        # Reuse existing due date when not supplied.
        if not due_date or not due_date.strip():
            due_date = existing_due_date or ""

        if current_status not in STATUS_PIPELINE:
            return json.dumps({
                "success": False,
                "error": f"Unsupported current status: {current_status}"
            })

        current_index = STATUS_PIPELINE.index(current_status)
        target_index = STATUS_PIPELINE.index(target_status)

        if target_index < current_index:
            return json.dumps({
                "success": False,
                "error": "Backward status transitions are not supported"
            })

        if target_index == current_index:
            return json.dumps({
                "success": True,
                "issue_id": issue_id,
                "previous_status": current_status,
                "final_status": target_status,
                "estimated_hours": estimated_hours,
                "existing_spent_hours": existing_spent_hours,
                "due_date": due_date or None,
                "message": (
                    f"Ticket #{issue_id} is already in {target_status}"
                )
            })

        development_index = STATUS_PIPELINE.index(
            "Develop In Progress"
        )

        testing_index = STATUS_PIPELINE.index(
            "Testing In-progress"
        )

        qa_index = STATUS_PIPELINE.index(
            "QA Verified"
        )

        closed_index = STATUS_PIPELINE.index(
            "Closed"
        )

        # Determine whether this operation enters Development.
        enters_development = (
            current_index < development_index <= target_index
        )

        # Estimated hours are mandatory when entering Development.
        if enters_development:
            if estimated_hours is None or estimated_hours <= 0:
                return json.dumps({
                    "success": False,
                    "requires_input": True,
                    "missing_field": "estimated_hours",
                    "error": (
                        "Estimated hours are required when entering "
                        "Develop In Progress."
                    )
                })

            # Due date is mandatory when entering Development.
            # Reuse existing due date; otherwise default to today's IST date.
            if not due_date:
                due_date = datetime.now(
                    ZoneInfo("Asia/Kolkata")
                ).strftime("%Y-%m-%d")

            try:
                datetime.strptime(due_date, "%Y-%m-%d")
            except ValueError:
                return json.dumps({
                    "success": False,
                    "error": "Invalid due date. Expected YYYY-MM-DD."
                })

        # Testing, QA Verified and Closed require spent time
        # and Done ratio = 100%.
        completion_status_indexes = (
            testing_index,
            qa_index,
            closed_index
        )

        requires_completion_fields = any(
            current_index < index <= target_index
            for index in completion_status_indexes
        )

        # Existing positive spent time is preserved.
        # Zero or missing spent time means a new entry is required.
        should_log_spent_time = (
            requires_completion_fields
            and (
                existing_spent_hours is None
                or existing_spent_hours <= 0
            )
        )

        if should_log_spent_time:

            # Use the supplied spent time, otherwise fall back to estimate.
            if spent_hours is None:
                spent_hours = estimated_hours
            else:
                spent_hours = parse_hours(spent_hours)

            if spent_hours is None or spent_hours <= 0:
                return json.dumps({
                    "success": False,
                    "requires_input": True,
                    "missing_field": "spent_hours",
                    "error": (
                        "Spent time is required. No valid existing "
                        "spent time or estimated hours were found."
                    )
                })

        transitions = STATUS_PIPELINE[
            current_index + 1:target_index + 1
        ]

        spent_time_logged = False

        for index, status in enumerate(transitions):

            # Apply estimated hours and due date when entering Development.
            estimate = (
                estimated_hours
                if status == "Develop In Progress"
                else None
            )

            transition_due_date = (
                due_date
                if status == "Develop In Progress"
                else None
            )

            # Set Done ratio to 100% when entering Testing,
            # QA Verified or Closed.
            done_ratio = (
                100
                if status in [
                    "Testing In-progress",
                    "QA Verified",
                    "Closed"
                ]
                else None
            )

            started = time.perf_counter()

            transition_status(
                page,
                issue_id,
                status,
                estimated_hours=estimate,
                due_date=transition_due_date,
                done_ratio=done_ratio,

                # First transition reuses the edit page already open.
                open_page=(index != 0)
            )

            timing(f"Status transition: {status}", started)

            # Log spent time once at the first applicable status.
            if (
                status in [
                    "Testing In-progress",
                    "QA Verified",
                    "Closed"
                ]
                and should_log_spent_time
                and not spent_time_logged
            ):
                started = time.perf_counter()

                log_spent_time(
                    page,
                    issue_id,
                    spent_hours
                )

                timing("Spent-time logging", started)
                spent_time_logged = True

        # Verify once after all transitions.
        started = time.perf_counter()

        verification = verify_ticket(
            page,
            issue_id,
            target_status
        )

        timing("Final ticket verification", started)
        timing("TOTAL update operation", total_start)

        if spent_time_logged:
            spent_time_action = "logged"
        elif existing_spent_hours is not None and existing_spent_hours > 0:
            spent_time_action = "preserved_existing"
        else:
            spent_time_action = "not_required"

        return json.dumps({
            "success": True,
            "issue_id": issue_id,
            "previous_status": current_status,
            "final_status": target_status,
            "estimated_hours": estimated_hours,
            "existing_spent_hours": existing_spent_hours,
            "spent_hours_logged": (
                spent_hours if spent_time_logged else None
            ),
            "spent_time_action": spent_time_action,
            "existing_due_date": existing_due_date or None,
            "due_date": due_date or None,
            "done_ratio": (
                100
                if target_index >= testing_index
                and target_index > current_index
                else None
            ),
            "verification": verification,
            "message": (
                f"Ticket #{issue_id} successfully updated "
                f"to {target_status}"
            )
        }, ensure_ascii=False)

    async def update_ticket(
        issue_id: str,
        target_status: str,
        estimated_hours: float | None = None,
        spent_hours: float | None = None,
        due_date: str = ""
    ) -> str:

        started = time.perf_counter()

        try:
            result = await browser_session.run(
                update_on_page,
                issue_id,
                target_status,
                estimated_hours,
                spent_hours,
                due_date
            )

            print(
                f"[TIMING] update_ticket tool total: "
                f"{time.perf_counter() - started:.2f}s"
            )

            return result

        except Exception as error:
            print(
                f"[TIMING] update_ticket failed after "
                f"{time.perf_counter() - started:.2f}s"
            )

            return json.dumps({
                "success": False,
                "error": str(error)
            })

    return StructuredTool.from_function(
        coroutine=update_ticket,
        name="update_ticket",
        description=(
            "Update a PMS ticket directly using its ID. "
            "Execute sequential status transitions. "
            "When entering Develop In Progress, estimated hours "
            "and due date are mandatory. Reuse existing values; "
            "default a missing due date to today's Asia/Kolkata date. "
            "When entering Testing In-progress, QA Verified or Closed, "
            "ensure spent time is recorded and set Done ratio to 100%. "
            "Preserve existing positive spent time without duplicates. "
            "If spent time is missing or zero, use supplied spent hours "
            "or fall back to existing estimated hours. "
            "Ask for input only when a mandatory value is unavailable."
        ),
        args_schema=UpdateTicketInput
    )
