
import os
import asyncio
import time
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage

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

        # PHASE 3: Conversation.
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

            started = time.perf_counter()


            # Invoke the asynchronous LangGraph workflow.
            result = await search_graph.ainvoke({
                "messages": conversation_messages
            })

            print(
                f"\n[TIMING] Complete conversation turn: "
                f"{time.perf_counter() - started:.2f}s"
            )
            # Preserve complete conversation history.
            conversation_messages = result["messages"]

            response = conversation_messages[-1]

            print("\nAgent:", response.content)

    finally:

        # Close the browser when the conversation ends.
        await browser_session.close()


if __name__ == "__main__":
    asyncio.run(main())

