from langgraph.graph import StateGraph, START, END

from langgraph.prebuilt import ToolNode, tools_condition

from agent.state import MessagesState
from agent.nodes import create_agent_node   

from tools.issue_search import create_issue_search_tool
from tools.issue_update import create_issue_update_tool


def create_search_graph(issues):
    search_tool = create_issue_search_tool(issues)
    update_tool = create_issue_update_tool()

    available_tools = [search_tool, update_tool]

    agent_node = create_agent_node(available_tools)

    builder = StateGraph(MessagesState)

    builder.add_node("agent", agent_node)
    builder.add_node("tools", ToolNode(available_tools))

    builder.add_edge(START, "agent")
    builder.add_conditional_edges(
        "agent",
        tools_condition,
        {"tools": "tools", END: END}
    )
    builder.add_edge("tools", "agent")

    return builder.compile()