from langgraph.graph import StateGraph, START, END

from langgraph.prebuilt import ToolNode, tools_condition

from agent.state import MessagesState
from agent.nodes import create_agent_node   

from tools.create_ticket_tool import create_ticket_tool
from tools.search_ticket_tool import search_ticket_tool
from tools.update_ticket_tool import update_ticket_tool


def create_graph(browser_session):
    create_tool = create_ticket_tool(browser_session)
    search_tool = search_ticket_tool(browser_session)
    update_tool = update_ticket_tool(browser_session)

    available_tools = [search_tool, create_tool, update_tool]

    agent_node = create_agent_node(available_tools) # Bind all available tools, along with their descriptions and input schemas, to the LLM so it can decide which tool to call.
    builder = StateGraph(MessagesState) # Define the graph state to maintain conversation messages across all nodes and workflow executions.

    builder.add_node("agent", agent_node) # Register the agent node, which invokes the LLM to decide the next action/tool.
    builder.add_node("tools", ToolNode(available_tools)) # Register the tool node, which executes the Python functions requested by the LLM with the provided arguments.

    builder.add_edge(START, "agent")  # Define the starting point of the graph; execution begins with the agent node.
    builder.add_conditional_edges(
        "agent",
        tools_condition,      #After agent node is executed, # Check the agent's response: if it contains tool calls, route execution to the tools node; otherwise, end the graph.
        {"tools": "tools", END: END}
    )
    builder.add_edge("tools", "agent") # After tool execution, return to the agent node so the LLM can process the tool results and decide the next action, forming an agentic loop.

    return builder.compile()