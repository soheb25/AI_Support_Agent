from langgraph.graph import StateGraph, START, END
from app.schemas.state_schema import GraphState
from app.agents.intent_agent import classify_intent
from app.agents.resolution_agent import execute_resolution
from app.agents.resolution_agent_context import execute_resolution_context_only
from app.agents.rag_agent import execute_rag
from app.agents.rag_agent_context import execute_rag_context_only
from app.agents.escalation_agent import handle_escalation
import logging

def route_intent(state: GraphState):
    intent = state.get("intent")
    if intent == "resolution":
        return "resolution_node"
    elif intent == "faq":
        return "rag_node"
    elif intent == "escalation":
        return "escalation_node"
    else:
        logging.getLogger(__name__).error("Unexpected intent: %r. Routing to escalation.", intent)
        return "escalation_node"

def _add_nodes_and_edges(workflow, resolution_fn, rag_fn):
    workflow.add_node("intent_classifier", classify_intent)
    workflow.add_node("resolution_node", resolution_fn)
    workflow.add_node("rag_node", rag_fn)
    workflow.add_node("escalation_node", handle_escalation)
    workflow.add_edge(START, "intent_classifier")
    workflow.add_conditional_edges(
        "intent_classifier", route_intent,
        {"resolution_node": "resolution_node", "rag_node": "rag_node", "escalation_node": "escalation_node"}
    )
    workflow.add_edge("resolution_node", END)
    workflow.add_edge("rag_node", END)
    workflow.add_edge("escalation_node", END)

def build_graph(checkpointer=None):
    """Full graph — agents generate final_response directly."""
    workflow = StateGraph(GraphState)
    _add_nodes_and_edges(workflow, execute_resolution, execute_rag)
    return workflow.compile(checkpointer=checkpointer)

def build_stream_graph(checkpointer=None):
    """Stream graph — agents only gather context, no final_response generation."""
    workflow = StateGraph(GraphState)
    _add_nodes_and_edges(workflow, execute_resolution_context_only, execute_rag_context_only)
    return workflow.compile(checkpointer=checkpointer)

build_context_graph = build_graph
