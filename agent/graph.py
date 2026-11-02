from langgraph.graph import StateGraph, START, END

from langgraph.prebuilt import ToolNode, tools_condition

from agent.state import MessagesState
from agent.nodes import create_agent_node

from tools.issue_search import create_issue_search_tool


def create_search_graph(issues):

    # Create tool with the extracted PMS issues
    search_tool = create_issue_search_tool(issues)

    # Create agent node
    agent_node = create_agent_node(search_tool)

    # Create graph
    builder = StateGraph(MessagesState)

    # Register nodes
    builder.add_node("agent", agent_node)

    builder.add_node(
        "tools",
        ToolNode([search_tool])
    )

    # Define edges
    builder.add_edge(START, "agent")

    # Decide whether to execute a tool or finish
    builder.add_conditional_edges(
        "agent",
        tools_condition,
        {
            "tools": "tools",
            END: END
        }
    )

    # Return tool results to the LLM
    builder.add_edge("tools", "agent")

    return builder.compile()