from langgraph.graph import END, START, StateGraph

from agents.calling_agent import run_calling_agent
from agents.decision_agent import run_decision_agent, run_human_handoff
from agents.detail_agent import run_detail_agent
from models.schemas import CallState


def _route_after_call(state: CallState) -> str:
    """Send confirmed or rescheduled calls to detail collection; others to decision."""
    if state.get("key_pressed") in ("1", "3"):
        return "detail_node"
    return "decision_node"


def _route_after_decision(state: CallState) -> str:
    """Route escalated calls to human_handoff_node and completed calls to END."""
    if state.get("needs_human"):
        return "human_handoff_node"
    return END


def build_call_graph():
    """Construct and compile the LangGraph workflow connecting all three agents."""
    graph = StateGraph(CallState)
    graph.add_node("calling_node", run_calling_agent)
    graph.add_node("detail_node", run_detail_agent)
    graph.add_node("decision_node", run_decision_agent)
    graph.add_node("human_handoff_node", run_human_handoff)

    graph.add_edge(START, "calling_node")
    graph.add_conditional_edges("calling_node", _route_after_call)
    graph.add_edge("detail_node", "decision_node")
    graph.add_conditional_edges("decision_node", _route_after_decision)
    graph.add_edge("human_handoff_node", END)

    return graph.compile()
