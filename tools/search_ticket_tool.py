import json

from rapidfuzz import fuzz
from playwright.sync_api import sync_playwright
from langchain_core.tools import StructuredTool

from config.settings import AUTH_FILE
from browser.authentication import is_authenticated, login
from browser.ticket_navigator import navigate_to_tickets, extract_tickets

def search_ticket_tool():

    # This function executes whenever the LLM calls search_ticket.
    def search_ticket(
        query: str,
        related_terms: list[str] = None,
        limit: int = 10
    ) -> str:

        # Open a separate Playwright session for searching PMS tickets.
        with sync_playwright() as playwright:

            browser = playwright.chromium.launch(headless=True)

            context = browser.new_context(storage_state=AUTH_FILE)
            page = context.new_page()

            try:
                # Verify the PMS session before accessing tickets.
                if not is_authenticated(page):
                    print("PMS session expired. Logging in...")
                    login(page)
                    context.storage_state(path=AUTH_FILE)

                # Navigate to the filtered PMS issues page.
                navigate_to_tickets(page)

                # Extract the currently available tickets from PMS.
                issues = extract_tickets(page)

                # Combine the original query with related search terms.
                search_terms = [query] + (related_terms or [])

                results = []

                for issue in issues:

                    subject = issue.get("subject") or ""
                    description = issue.get("description") or ""

                    searchable_text = f"{subject} {description}"

                    # Calculate the highest similarity across search terms.
                    score = max(
                        (
                            fuzz.token_set_ratio(term, searchable_text)
                            for term in search_terms
                            if term and term.strip()
                        ),
                        default=0
                    )

                    results.append({
                        **issue,
                        "match_score": round(score, 2)
                    })

                # Sort tickets by highest matching score.
                results.sort(
                    key=lambda item: item["match_score"],
                    reverse=True
                )

                # Return only the top matching tickets.
                matches = results[:limit]

                return json.dumps({
                    "query": query,
                    "total_issues": len(issues),
                    "matches": matches
                }, ensure_ascii=False, default=str)

            finally:
                context.close()
                browser.close()

    # Register the Python function as a LangChain tool.
    return StructuredTool.from_function(
        func=search_ticket,
        name="search_ticket",
        description=(
            "Search for PMS tickets using their subject and description. "
            "Use this tool when the user wants to find or retrieve a ticket. "
            "Provide the original search query and alternative phrases, "
            "synonyms, and related keywords that express the same meaning."
        )
    )