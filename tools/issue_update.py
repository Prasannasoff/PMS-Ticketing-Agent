
import json

from langchain_core.tools import StructuredTool

from browser.issue_updater import transition_status
from config.settings import STATUS_PIPELINE


def create_issue_update_tool(page):

    def update_issue(
        issue_id: str,
        target_status: str,
        estimated_hours: float = None
    ) -> str:
        """
        Update an existing PMS ticket.

        Args:
            issue_id: Existing PMS ticket ID.
            target_status: Desired final status.
            estimated_hours: Estimated time in hours.
        """

        if not issue_id.isdigit():
            return json.dumps({
                "success": False,
                "error": "Invalid ticket ID"
            })

        if target_status not in STATUS_PIPELINE:
            return json.dumps({
                "success": False,
                "error": f"Unsupported status: {target_status}"
            })

        if (
            target_status in STATUS_PIPELINE[1:]
            and estimated_hours is None
        ):
            return json.dumps({
                "success": False,
                "error": "Estimated time is required"
            })

        try:

            # Open the existing ticket and inspect its current status.
            from browser.issue_updater import open_edit_page

            open_edit_page(page, issue_id)

            current_status = page.locator(
                "#issue_status_id"
            ).locator("option:checked").inner_text().strip()

            current_index = STATUS_PIPELINE.index(current_status)
            target_index = STATUS_PIPELINE.index(target_status)

            if target_index < current_index:
                return json.dumps({
                    "success": False,
                    "error": (
                        f"Backward transition not allowed by this workflow: "
                        f"{current_status} -> {target_status}"
                    )
                })

            if target_index == current_index:
                return json.dumps({
                    "success": True,
                    "issue_id": issue_id,
                    "status": current_status,
                    "message": "Ticket is already in the requested status."
                })

            # Move through each required status in order.
            for status in STATUS_PIPELINE[current_index + 1:target_index + 1]:

                estimate = (
                    estimated_hours
                    if status == "Develop In Progress"
                    else None
                )

                done_ratio = (
                    100
                    if status == "Closed"
                    else None
                )

                transition_status(
                    page=page,
                    issue_id=issue_id,
                    status=status,
                    estimated_hours=estimate,
                    done_ratio=done_ratio
                )

            return json.dumps({
                "success": True,
                "issue_id": issue_id,
                "previous_status": current_status,
                "final_status": target_status,
                "estimated_hours": estimated_hours
            })

        except Exception as error:

            return json.dumps({
                "success": False,
                "issue_id": issue_id,
                "error": str(error)
            })

    return StructuredTool.from_function(
        func=update_issue,
        name="update_issue",
        description=(
            "Update an existing PMS ticket's status and estimated time. "
            "Use only after the user has explicitly confirmed the ticket "
            "and requested update. Provide the exact ticket ID, desired "
            "final status, and estimated time. The tool executes all "
            "intermediate status transitions in order."
        )
    )
