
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

# Factory function: A factory function is a function that creates and returns another function or object without executing the created function. The returned function can access variables from the factory function's scope even after the factory function has finished executing. This behavior is called a closure.
# This function executes only during graph initialization.
def create_agent_node(tools):

    llm = ChatGroq(
        model="openai/gpt-oss-20b",
        temperature=0
    )
    # Initialize the LLM once when the factory function is called.
    # It is not initialized again every time the agent node executes.
    llm_with_tools = llm.bind_tools(tools)
    # Bind the available tools to the LLM.
    # This provides the LLM with tool names, descriptions and input schemas.

    def agent_node(state):

        messages = [
            SystemMessage(content=SYSTEM_PROMPT)
        ] + state["messages"]

        # The inner function can access variables from its outer function,
        # such as llm_with_tools, even after create_agent_node() has finished.
        # This behavior is called a closure.

        response = llm_with_tools.invoke(messages)

        return {
            "messages": [response]
        }

    return agent_node # It Returns the inner function itself, not its execution result of inner function.
    # The inner function is not executed here.
    # LangGraph will execute it later when search_graph.invoke() is called.
