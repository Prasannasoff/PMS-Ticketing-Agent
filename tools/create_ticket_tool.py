from config.settings import (
    CURRENT_SPRINT_ID,
)
from browser.ticket_creator import create_pms_ticket
from langchain_core.tools import StructuredTool
from config.settings import CURRENT_SPRINT_ID
from browser.ticket_creator import create_pms_ticket


def create_ticket_tool(page):
    # This function contains the actual ticket creation logic.
    # LangGraph executes it when the LLM calls the create_ticket tool.
    def create_ticket(
        subject: str,
        description: str,
        target_status: str = "Open / New",
        estimated_hours: float = None,
        spent_hours: float = None
    ) -> str:

        # Prepare the ticket details received from the LLM.
        ticket_data = {
            "subject": subject,
            "description": description,
            "target_status": target_status,
            "estimated_hours": estimated_hours,
            "spent_hours": spent_hours
        }

        # Apply configured default values.
        ticket_data["tracker"] = "Task"
        ticket_data["status"] = "Open / New"
        ticket_data["priority"] = "High"
        ticket_data["assignee"] = "<< me >>"

        ticket_data["client"] = "Generic"
        ticket_data["layer"] = "Backend"
        ticket_data["product"] = "Generic"

        ticket_data["target_version_id"] = CURRENT_SPRINT_ID

        # Create the ticket in PMS using Playwright.
        created_ticket = create_pms_ticket(page, ticket_data)

        issue_id = created_ticket["id"]

        print(f"\nCreated ticket: #{issue_id}")

        # Return the creation result to the LLM.
        return {
            "success": True,
            "id": issue_id,
            "url": created_ticket["url"],
            "subject": subject,
            "final_status": "Open / New"
        }

    # Register the Python function as a LangChain tool.
    return StructuredTool.from_function(
        func=create_ticket,
        name="create_ticket",
        description=(
            "Create a new PMS ticket. "
            "Provide the ticket subject and description. "
            "Optionally provide the requested target status, "
            "estimated hours and spent hours. "
            "The ticket is initially created with Open / New status. "
            "Use update_issue separately if further status transitions are required. "
            "Execute only after explicit user approval."
        )
    )