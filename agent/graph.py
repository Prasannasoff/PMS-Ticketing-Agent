from langgraph.graph import StateGraph, START, END

from langgraph.prebuilt import ToolNode, tools_condition

from agent.state import MessagesState
from agent.nodes import create_agent_node   

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt

from langchain_core.messages import ToolMessage

from tools.create_ticket_tool import create_ticket_tool
from tools.search_ticket_tool import search_ticket_tool
from tools.update_ticket_tool import update_ticket_tool

# Initialize an in-memory checkpointer to save graph state.
checkpointer = InMemorySaver()

def create_graph(browser_session):
    create_tool = create_ticket_tool(browser_session)
    search_tool = search_ticket_tool(browser_session)
    update_tool = update_ticket_tool(browser_session)

    available_tools = [search_tool, create_tool, update_tool]

    write_tool_names = {create_tool.name,update_tool.name} #Only write only tools need approval(that is create and update)

    agent_node = create_agent_node(available_tools) # Bind all available tools, along with their descriptions and input schemas, to the LLM so it can decide which tool to call.

    # Define the approval node responsible for getting human authorization
    # before executing ticket creation or update operations.
    def approval_node(state):

        # Retrieve the latest AI response containing the requested tool calls.
        last_message = state["messages"][-1]

        # Get the write operation tools that require approval.
        write_calls = [
            call for call in last_message.tool_calls
            if call["name"] in write_tool_names
        ]

        approval_details = [
            {
                "tool": call["name"],
                "arguments": call["args"]
            }
            for call in write_calls
        ]

        # Use LangGraph's interrupt() function to pause graph execution
        # and wait for explicit human approval which is get from user in main.py
        # When interrupted, LangGraph saves the current graph state
        # (including the pending tool calls) through the configured checkpointer.
        # The graph remains paused until it is resumed with Command(resume=decision),
        # allowing execution to continue from the interruption point.
        decision = interrupt({
            "type": "human_approval",
            "message": "Please approve the operation.",
            "operations": approval_details
        })

        # Check the approval decision received from main.py when the graph resumes.
        # If approved, allow the workflow to continue to the ToolNode
        # where the requested write operations will be executed.
        if decision.get("approved") is True:
            return {"approval_status": "approved"}

        # If the user rejects the operation, create rejection messages
        # for the pending tool calls so the LLM knows that the operations
        # were rejected and must not be executed.
        rejection_messages = [
            ToolMessage(
                content="The user rejected this operation.",
                tool_call_id=call["id"]
            )
            for call in last_message.tool_calls
        ]

        return {
            "approval_status": "rejected",
            "messages": rejection_messages
        }

    # CONDITIONAL ROUTING #If Write tools then approval node, if no tools then end node, if read only tools then tools node.
    def route_after_agent(state):

        last_message = state["messages"][-1]

        if not last_message.tool_calls:
            return END

        # If the LLM requested a write operation,
        # approval must happen before ToolNode.
        if any(
            call["name"] in write_tool_names
            for call in last_message.tool_calls
        ):
            return "approval"

        # Read-only tools can execute directly.
        return "tools"

    def route_after_approval(state):

        if state["approval_status"] == "approved":  #If tool approved from approvval node then execute tools otherwise execute agent node
            return "tools"

        return "agent"

    
    builder = StateGraph(MessagesState) # Define the graph state to maintain conversation messages across all nodes and workflow executions.

    builder.add_node("agent", agent_node) # Register the agent node, which invokes the LLM to decide the next action/tool.
    builder.add_node("approval", approval_node)  #Interupts the flow, and asks for Human Approval
    builder.add_node("tools", ToolNode(available_tools)) # Register the tool node, which executes the Python functions requested by the LLM with the provided arguments.

    builder.add_edge(START, "agent")  # Define the starting point of the graph; execution begins with the agent node.
    # builder.add_conditional_edges(
    #     "agent",
    #     tools_condition,      #tools_condition checks whether the latest AI message contains tool calls. Here, After agent node is executed, # Check the agent's response: if it contains tool calls, route execution to the tools node; otherwise, end the graph.
    #     {"tools": "tools", END: END}
    # )

    builder.add_conditional_edges(
        "agent",
        route_after_agent,
        {
            "approval": "approval",
            "tools": "tools",
            END: END
        }
    )

    builder.add_conditional_edges(
        "approval",
        route_after_approval,
        {
            "tools": "tools",
            "agent": "agent"
        }
    )

    builder.add_edge("tools", "agent") # After tool execution, return to the agent node so the LLM can process the tool results and decide the next action, forming an agentic loop.

    # Compile the graph with the checkpointer enabled.
    return builder.compile(checkpointer=checkpointer)