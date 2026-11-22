
import os
import asyncio
import time
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langgraph.types import Command
from config.settings import (
    AUTH_FILE,
    CURRENT_SPRINT_ID,
    CURRENT_SPRINT_NAME
)

from agent.graph import create_graph
from browser.session import BrowserSession


load_dotenv()


async def main():

    os.makedirs(
        os.path.dirname(AUTH_FILE),
        exist_ok=True
    )

    browser_session = BrowserSession(
        headless=True
    )

    try:

        # PHASE 1: Start the persistent browser and authenticate.
        await browser_session.start()

        print(
            f"\nCurrent sprint: {CURRENT_SPRINT_NAME}"
            f"\nCurrent sprint ID: {CURRENT_SPRINT_ID}"
        )

        # PHASE 2: Initialize the agent with the shared browser session.
        search_graph = create_graph(browser_session)

        print("\nPMS Ticket Agent is ready!")

        config = {
            "configurable": {
                # Unique identifier for this conversation thread.
        # LangGraph uses this thread_id to save and retrieve the corresponding
        # checkpoint, including conversation messages and graph execution state.
        # Reusing the same thread_id maintains the existing conversation history,
        # while using a different thread_id starts a separate conversation.
                "thread_id": "pms-ticket-agent-session"
            }
        }

        pending_approval = False

        while True:

            user_input = input("\nYou: ").strip()

            if user_input.lower() in ["exit", "quit"]:
                break

            if not user_input:
                continue

            started = time.perf_counter()

            if pending_approval:

                # Only explicit approval or rejection is accepted.
                normalized = user_input.lower()

                if normalized in ["yes", "approve", "approved", "confirm"]:
                    decision = {"approved": True}

                elif normalized in ["no", "cancel", "reject", "rejected",
                                    "don't proceed", "dont proceed"]:
                    decision = {"approved": False}

                else:
                    print(
                        "\nAgent: Please respond with yes or no "
                        "to approve or reject the proposed operation."
                    )
                    continue

                # Resume the existing interrupted workflow. and pass the approved status to graphs
                result = await search_graph.ainvoke(
                    Command(resume=decision),
                    config=config
                )

            else :
                 # Start a new graph turn using the existing checkpoint.
                result = await search_graph.ainvoke(
                {
                    "messages": [
                        HumanMessage(content=user_input)
                    ]
                },
                config=config
            )

            print(
                    f"\n[TIMING] Complete conversation turn: "
                    f"{time.perf_counter() - started:.2f}s"
                )

                # Check whether the graph is waiting for approval.
            interrupts = result.get("__interrupt__", [])

            if interrupts:

                pending_approval = True

                approval_details = interrupts[0].value

                print("\nAgent: ", approval_details["message"])

                for operation in approval_details["operations"]:

                    print(f"\nOperation: {operation['tool']}")

                    for key, value in operation["arguments"].items():
                            print(f"{key}: {value}")

                print("\nDo you approve this operation? (yes/no)")

            else :
                pending_approval = False
                # Retrieve the latest AI response from the graph state.
                response = result["messages"][-1]
                print("\nAgent:", response.content)

    finally:

        # Close the browser when the conversation ends.
        await browser_session.close()


if __name__ == "__main__":
    asyncio.run(main())

