
import json
from playwright.sync_api import sync_playwright
from langchain_core.tools import StructuredTool
from datetime import datetime
from zoneinfo import ZoneInfo

from config.settings import (
    PMS_BASE_URL,
    AUTH_FILE,
    STATUS_PIPELINE,
    ISSUE_FIELDS
)
from browser.authentication import is_authenticated, login
from browser.issue_updater import open_edit_page, transition_status


def create_issue_update_tool():

    def update_issue(issue_id: str, target_status: str, estimated_hours: float = None, due_date: str = "") -> str:

        if not issue_id.isdigit():
            return json.dumps({"success": False, "error": "Invalid ticket ID"})

        if target_status not in STATUS_PIPELINE:
            return json.dumps({"success": False, "error": "Unsupported target status"})

        if target_status == "Develop In Progress":

            if not due_date or not due_date.strip():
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
            
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=True)

                context = browser.new_context(storage_state=AUTH_FILE)
                page = context.new_page()

                try:
                    if not is_authenticated(page):
                        login(page)

                    open_edit_page(page, issue_id)

                    current_status = (
                        page.locator(ISSUE_FIELDS["status"])
                        .locator("option:checked")
                        .inner_text()
                        .strip()
                    )

                    if current_status not in STATUS_PIPELINE:
                        return json.dumps({
                            "success": False,
                            "error": f"Current status '{current_status}' is not supported by the configured pipeline"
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
                            "message": f"Ticket #{issue_id} is already in {target_status}"
                        })

                    if target_index > 0 and estimated_hours is None:
                        return json.dumps({
                            "success": False,
                            "error": "Estimated hours are required"
                        })

                    for status in STATUS_PIPELINE[current_index + 1:target_index + 1]:

                        estimate = estimated_hours if status == "Develop In Progress" else None
                        done_ratio = 100 if status == "Closed" else None

                        transition_status(
                            page,
                            issue_id,
                            status,
                            due_date=due_date if status == "Develop In Progress" else None,
                            estimated_hours=estimate,
                            done_ratio=done_ratio
                        )

                    return json.dumps({
                        "success": True,
                        "issue_id": issue_id,
                        "final_status": target_status,
                        "estimated_hours": estimated_hours,
                        "due_date": due_date
                    })

                finally:
                    context.close()
                    browser.close()

        except Exception as error:
            return json.dumps({
                "success": False,
                "error": str(error)
            })

    return StructuredTool.from_function(
        func=update_issue,
        name="update_issue",
       description=(
    "Update an existing PMS ticket's status, estimated hours, and due date. "
    "A due date and estimated hours is mandatory when moving to Develop In Progress. "
    "Accept due dates in natural language and convert them to YYYY-MM-DD format. "
    "If no due date is provided, default to the current date in Asia/Kolkata timezone. "
    "Execute only after explicit user confirmation. "
    "Automatically execute all intermediate status transitions."
)
    )
