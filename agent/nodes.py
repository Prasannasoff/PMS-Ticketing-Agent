from langchain_groq import ChatGroq

from langchain_core.messages import SystemMessage

from langgraph.prebuilt import ToolNode, tools_condition


SYSTEM_PROMPT = """
You are an intelligent PMS Ticket Management Agent.

Your responsibility is to understand user requests and identify
the appropriate PMS tickets.

Available tool:
- search_issues: Search existing PMS tickets.

Instructions:

1. Understand the meaning of the user's request.
2. Do not depend on exact ticket titles or exact wording.
3. Identify the important concepts in the request.
4. Generate alternative phrases, synonyms and related keywords.
5. If the user wants to find a ticket, you MUST call search_issues.
6. Never invent ticket IDs or ticket titles.
7. Evaluate the returned candidates carefully.
8. If multiple tickets appear relevant, show them and ask the
   user which one they mean.
9. If no relevant ticket is found, inform the user.
10. Do not perform any ticket updates.

When presenting results, include:
- Ticket ID
- Subject
- Status
- Assignee
- Priority
- Match score

The match score is a lexical similarity score, not a probability
that the ticket is correct.
"""


def create_agent_node(tool):

    llm = ChatGroq(
        model="openai/gpt-oss-20b",
        temperature=0
    )

    llm_with_tools = llm.bind_tools([tool])

    def agent_node(state):

        messages = [
            SystemMessage(content=SYSTEM_PROMPT)
        ] + state["messages"]

        response = llm_with_tools.invoke(messages)

        return {
            "messages": [response]
        }

    return agent_node