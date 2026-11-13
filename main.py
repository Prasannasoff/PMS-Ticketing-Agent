
import os

from dotenv import load_dotenv
from playwright.sync_api import sync_playwright
from langchain_core.messages import HumanMessage

from config.settings import AUTH_FILE, CURRENT_SPRINT_NAME
from browser.authentication import is_authenticated, login
from browser.issue_navigator import navigate_to_issues, extract_issues
from agent.graph import create_search_graph
from workflows.ticket_workflow import create_and_process_ticket, validate_ticket
from workflows.ticket_parser import TicketRequestParser
from browser.issue_updater import open_edit_page


load_dotenv()


def is_create_request(message):
    message = message.lower().strip()

    creation_phrases = [
        "create a ticket",
        "create me a ticket",
        "create ticket",
        "raise a ticket",
        "raise ticket",
        "new ticket",
        "make a ticket"
    ]

    return any(phrase in message for phrase in creation_phrases)


def show_ticket_draft(ticket):
    print("\n" + "=" * 55)
    print("              TICKET APPROVAL")
    print("=" * 55)

    print(f"\nSubject       : {ticket.subject}")
    print(f"Description   : {ticket.description}")
    print("Tracker       : Task")
    print("Status        : Open / New")
    print("Priority      : High")
    print("Assignee      : Me")
    print(f"Sprint        : {ticket.sprint}")
    print("Client        : Generic")
    print("Layer         : Backend")
    print("Product       : Generic")
    print(f"Target status : {ticket.target_status}")
    print(f"Estimated     : {ticket.estimated_hours}")
    print(f"Spent time    : {ticket.spent_hours}")

    print("\n" + "=" * 55)
    print(f"\nAre you okay with this ticket name?\n{ticket.subject}")


def main():
    os.makedirs(os.path.dirname(AUTH_FILE), exist_ok=True)

    ticket_parser = TicketRequestParser()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)

        context = browser.new_context(storage_state=AUTH_FILE) if os.path.exists(AUTH_FILE) else browser.new_context()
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
            # PHASE 2: Load PMS issues
            # ---------------------------------------

            navigate_to_issues(page)
            issues = extract_issues(page)

            search_graph = create_search_graph(issues) if issues else None #Creating Graph workflow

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

                # -----------------------------------
                # CREATE TICKET
                # -----------------------------------

                if is_create_request(user_input):
                    print("\nUnderstanding ticket requirements...")

                    try:
                        ticket = ticket_parser.parse(user_input)

                        if not ticket.sprint:
                            ticket.sprint = CURRENT_SPRINT_NAME

                        validate_ticket(ticket)

                    except ValueError as error:
                        print(f"\nCannot proceed: {error}")
                        continue

                    show_ticket_draft(ticket)

                    approval = input("\nApprove ticket creation? (yes/no): ").strip().lower()

                    if approval not in ["yes", "y", "approve", "ok"]:
                        print("\nTicket creation cancelled.")
                        continue

                    try:
                        result = create_and_process_ticket(page, ticket)

                        print("\n" + "=" * 55)
                        print("TICKET WORKFLOW COMPLETED")
                        print("=" * 55)
                        print(f"Ticket ID : {result['id']}")
                        print(f"Subject   : {result['subject']}")
                        print(f"Status    : {result['final_status']}")
                        print(f"URL       : {result['url']}")

                    except Exception as error:
                        print("\nTicket workflow stopped.")
                        print(f"Reason: {error}")
                        print("Check the ticket in PMS before retrying.")

                    # Clear old search context after ticket creation
                    conversation_messages.clear()
                    continue

                # -----------------------------------
                # EXISTING TICKET SEARCH / UPDATE
                # -----------------------------------

                if search_graph is None:
                    print("No PMS issues are currently available for searching.")
                    continue

                conversation_messages.append(HumanMessage(content=user_input))

                result = search_graph.invoke({"messages": conversation_messages})

                # IMPORTANT: Preserve the complete conversation history
                conversation_messages = result["messages"]

                response = conversation_messages[-1]

                print("\nAgent:", response.content)

        finally:
            context.close()
            browser.close()


if __name__ == "__main__":
    main()
