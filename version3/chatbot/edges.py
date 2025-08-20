from typing import Any
from langgraph.graph import StateGraph, END
from chatbot.nodes import (
    GraphState,
    classify_intent_node,
    general_agent_node,
    legal_agent_node,
    court_agent_node,
    doc_analysis_node
)

def should_end_from_legal_agent(state: GraphState):
    if state.get("request_judgement") or state.get("intent") == "doc_analysis":
        return "continue" 
    return "end"

def build_graph(general_agent: Any, legal_agent: Any, court_agent: Any):
    """Build the LangGraph with conditional routing."""
    graph = StateGraph(GraphState)

    # Register nodes
    graph.add_node("classify_intent", classify_intent_node)
    graph.add_node("general_agent", general_agent_node)
    graph.add_node("legal_agent", legal_agent_node)
    graph.add_node("court_agent", court_agent_node)
    graph.add_node("doc_analysis", doc_analysis_node)
    # classify_intent → general_agent or legal_agent
    graph.add_conditional_edges(
        "classify_intent",
        lambda s: "doc_analysis" if s["intent"] == "doc_analysis" else ("general_agent" if s["intent"] == "general_query" else "legal_agent"),
        {"doc_analysis": "doc_analysis", "general_agent": "general_agent", "legal_agent": "legal_agent"}
    )

    # general_agent → END
    graph.add_edge("general_agent", END)

    # legal_agent → court_agent or END
    graph.add_conditional_edges(
        "legal_agent",
        should_end_from_legal_agent,
        {"continue": "court_agent", "end": END}
    )
    # court_agent → END
    graph.add_edge("court_agent",END)

    # doc_analysis → legal_agent
    graph.add_edge("doc_analysis", "legal_agent")
    
    graph.set_entry_point("classify_intent")
    return graph
