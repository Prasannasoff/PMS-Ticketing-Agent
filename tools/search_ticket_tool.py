
import json

from rapidfuzz import fuzz
from pydantic import BaseModel, ConfigDict
from langchain_core.tools import StructuredTool

from config.settings import (
    CURRENT_SPRINT_ID,
    CURRENT_SPRINT_NAME
)

from browser.ticket_navigator import (
    navigate_to_tickets,
    extract_tickets
)


class SearchTicketInput(BaseModel):

    model_config = ConfigDict(extra="forbid")

    query: str = ""
    limit: int = 100


def search_ticket_tool(browser_session):

    def search_on_page(page, query, limit):

        # Always retrieve tickets assigned to me in the current sprint.
        navigate_to_tickets(page)

        issues = extract_tickets(page)

        # Empty query returns all matching tickets.
        if not query or not query.strip():

            matches = issues[:limit] if limit > 0 else issues

            return json.dumps({
                "success": True,
                "search_type": "current_sprint",
                "sprint_id": CURRENT_SPRINT_ID,
                "sprint_name": CURRENT_SPRINT_NAME,
                "assignee": "me",
                "total_issues": len(issues),
                "matches": matches
            }, ensure_ascii=False, default=str)

        # Fuzzy search using the original query.
        results = []

        for issue in issues:

            subject = issue.get("subject") or ""
            description = issue.get("description") or ""

            searchable_text = f"{subject} {description}"

            score = fuzz.token_set_ratio(
                query,
                searchable_text
            )

            results.append({
                **issue,
                "match_score": round(score, 2)
            })

        results.sort(
            key=lambda item: item["match_score"],
            reverse=True
        )

        matches = results[:limit] if limit > 0 else results

        return json.dumps({
            "success": True,
            "search_type": "fuzzy_search",
            "query": query,
            "sprint_id": CURRENT_SPRINT_ID,
            "sprint_name": CURRENT_SPRINT_NAME,
            "assignee": "me",
            "total_issues": len(issues),
            "matches": matches
        }, ensure_ascii=False, default=str)

    async def search_ticket(
        query: str = "",
        limit: int = 100
    ) -> str:

        return await browser_session.run(
            search_on_page,
            query,
            limit
        )

    return StructuredTool.from_function(
        coroutine=search_ticket,
        name="search_ticket",
        description=(
            "Search tickets assigned to the logged-in user "
            "in the current sprint only. "
            "Use an empty query to retrieve all tickets. "
            "Use a search phrase for topic-based fuzzy matching."
        ),
        args_schema=SearchTicketInput
    )
