import os

from dotenv import load_dotenv
from playwright.sync_api import sync_playwright
from langchain_core.messages import HumanMessage

from browser.authentication import (
    is_authenticated,
    login
)

from browser.issue_navigator import (
    navigate_to_issues,
    extract_issues
)

from agent.graph import create_search_graph


load_dotenv()

AUTH_FILE = "browser/.auth/state.json"


def main():

    os.makedirs("browser/.auth", exist_ok=True)

    # -------------------------------
    # PHASE 1: Retrieve PMS Issues
    # -------------------------------

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=False
        )

        if os.path.exists(AUTH_FILE):

            context = browser.new_context(
                storage_state=AUTH_FILE
            )

        else:

            context = browser.new_context()

        page = context.new_page()

        try:

            if not is_authenticated(page):

                print("PMS session expired. Logging in...")

                login(page)

                context.storage_state(
                    path=AUTH_FILE
                )

            else:

                print("Existing PMS session is valid")

            navigate_to_issues(page)

            issues = extract_issues(page)

        finally:

            browser.close()

    if not issues:
        print("No PMS issues available for searching.")
        return

    # -------------------------------
    # PHASE 2: Initialize AI Agent
    # -------------------------------

    search_graph = create_search_graph(issues)

    print("\nPMS Ticket Agent is ready!")

    # -------------------------------
    # PHASE 3: Accept User Input
    # -------------------------------

    while True:

        user_input = input("\nYou: ").strip()

        if user_input.lower() in ["exit", "quit"]:
            break

        if not user_input:
            continue

        result = search_graph.invoke({
            "messages": [
                HumanMessage(content=user_input)
            ]
        })

        response = result["messages"][-1]

        print("\nAgent:", response.content)


if __name__ == "__main__":
    main()