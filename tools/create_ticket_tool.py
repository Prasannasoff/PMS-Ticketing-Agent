
import json

from langchain_core.tools import StructuredTool

from config.settings import (
    CURRENT_SPRINT_ID,
    CURRENT_SPRINT_NAME,
    DEFAULT_TICKET
)

from browser.ticket_creator import create_pms_ticket


def create_ticket_tool(browser_session):

    def create_on_page(
        page,
        subject,
        description,
        target_status,
        estimated_hours,
        spent_hours
    ):

        ticket_data = {
            "subject": subject,
            "description": description,
            "target_status": target_status,
            "estimated_hours": estimated_hours,
            "spent_hours": spent_hours,
            **DEFAULT_TICKET,
            "target_version_id": CURRENT_SPRINT_ID
        }

        created_ticket = create_pms_ticket(
            page,
            ticket_data
        )

        return json.dumps({
            "success": True,
            "id": str(created_ticket["id"]),
            "url": created_ticket["url"],
            "subject": subject,
            "initial_status": "Open / New",
            "requested_target_status": target_status,
            "sprint_id": CURRENT_SPRINT_ID,
            "sprint_name": CURRENT_SPRINT_NAME
        })

    async def create_ticket(
        subject: str,
        description: str,
        target_status: str = "Open / New",
        estimated_hours: float = None,
        spent_hours: float = None
    ) -> str:

        return await browser_session.run(
            create_on_page,
            subject,
            description,
            target_status,
            estimated_hours,
            spent_hours
        )

    return StructuredTool.from_function(
        coroutine=create_ticket,
        name="create_ticket",
        description=(
            "Create a new PMS ticket. "
            "The ticket is initially created with Open / New status. "
            "Assignee defaults to the current user and sprint defaults "
            "to the automatically calculated current sprint. "
            "If a later target status is requested, call update_ticket "
            "separately using the exact ticket ID returned. "
            "Execute only after explicit user approval."
        )
    )
