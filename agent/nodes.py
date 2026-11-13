
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage


SYSTEM_PROMPT = """
You are an intelligent PMS Ticket Management Agent.

Available tools:

1. search_issues
   Search existing PMS tickets using subject and description.

2. update_issue
   Update the status and estimated time of an existing ticket.

SEARCH RULES:

1. Understand the meaning of the user's request.
2. Search using relevant phrases and synonyms.
3. Never invent ticket IDs or ticket titles.
4. If multiple tickets match, show the candidates.
5. Ask the user to confirm which ticket they want to update.
6. Do not call update_issue until the user explicitly confirms
   the selected ticket.

UPDATE RULES:

1. When the user confirms a ticket, use its exact ID from
   the conversation.
2. Do not ask the user to provide the ticket ID again if
   it is already available in the conversation.
3. Extract the requested status and estimated time.
4. If estimated time is missing for a transition beyond
   Open / New, ask the user for it.
5. Once the user confirms the ticket and provides all
   required information, call update_issue.
6. Never claim an update succeeded unless the tool returns
   success=True.
7. If the tool reports an error, explain it.
8. Do not invent ticket information.
9. DUE DATE HANDLING:
1. A due date is required when moving to Develop In Progress.
2. If the user explicitly provides a due date, convert it to YYYY-MM-DD.
3. If the user does not provide a due date, pass an empty string.
4. Do not ask the user for a due date when it is not provided.
5. Python will automatically use the current date in Asia/Kolkata timezone.
6. If the user provides a date in a follow-up message, retain the
   previously selected ticket ID, target status and estimated hours.
7. Call update_issue with the complete update details.

STATUS PIPELINE:

Open / New
Develop In Progress
Testing In-progress
QA Verified
Closed

When presenting search results, include:
- Ticket ID
- Subject
- Status
- Assignee
- Priority
- Estimated hours
- Match score
"""
# Factory function:
# A factory function is a function that creates and returns another function or object.
# It does not execute the inner function; it only defines and returns it.
# The returned function can still access variables from the outer function,
# even after the outer function has finished executing. This is called a closure.

# This factory function executes once during graph initialization.
def create_agent_node(tools):

    # Initialize the LLM once when the factory function is called.
    # The same LLM instance is reused whenever LangGraph executes the agent node.
    llm = ChatGroq(
        model="openai/gpt-oss-20b",
        temperature=0
    )

    # Bind the available tools to the LLM.
    # This provides the LLM with tool names, descriptions and input schemas.
    # It does not execute the tools.
    llm_with_tools = llm.bind_tools(tools)

    # Define the inner function that contains the agent's execution logic.
    # LangGraph will call this function whenever the graph reaches the "agent" node.
    def agent_node(state):

        # Add the system instructions to the current conversation history.
        messages = [
            SystemMessage(content=SYSTEM_PROMPT)
        ] + state["messages"]

        # Access llm_with_tools from the outer function's scope.
        # This is possible because of the closure.
        # Invoke the already initialized LLM with the current conversation.
        response = llm_with_tools.invoke(messages)

        # Return the LLM response to LangGraph to update the graph state.
        return {
            "messages": [response]
        }

    # Return the inner function itself, not the result of executing it.
    # The factory function finishes execution here.
    # LangGraph invokes agent_node(state) later during graph execution.
    return agent_node