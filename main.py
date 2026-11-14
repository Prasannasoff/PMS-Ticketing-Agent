import os

from dotenv import load_dotenv
from playwright.sync_api import sync_playwright
from langchain_core.messages import HumanMessage

from config.settings import AUTH_FILE
from browser.authentication import is_authenticated, login
from agent.graph import create_graph


load_dotenv()


def main():

    os.makedirs(os.path.dirname(AUTH_FILE), exist_ok=True)

    with sync_playwright() as p:

        browser = p.chromium.launch(headless=False)

        context = (
            browser.new_context(storage_state=AUTH_FILE)
            if os.path.exists(AUTH_FILE)
            else browser.new_context()
        )

        page = context.new_page()

        try:

            # ---------------------------------------
            # PHASE 1: Authenticate
            # ---------------------------------------

            if not is_authenticated(page):
                print("PMS session expired. Logging in...")
                login(page)
                context.storage_state(path=AUTH_FILE)
                print("PMS session saved.")
            else:
                print("Existing PMS session is valid.")

            # ---------------------------------------
            # PHASE 2: Initialize Agent
            # ---------------------------------------

            search_graph = create_graph()

            print("\nPMS Ticket Agent is ready!")

            # ---------------------------------------
            # PHASE 3: Conversation
            # ---------------------------------------

            conversation_messages = []

            while True:

                user_input = input("\nYou: ").strip()

                if user_input.lower() in ["exit", "quit"]:
                    break

                if not user_input:
                    continue

                conversation_messages.append(
                    HumanMessage(content=user_input)
                )

                result = search_graph.invoke({
                    "messages": conversation_messages
                })

                # Preserve the complete conversation history.
                conversation_messages = result["messages"]

                response = conversation_messages[-1]

                print("\nAgent:", response.content)

        finally:
            context.close()
            browser.close()


if __name__ == "__main__":
    main()