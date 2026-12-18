from langgraph.graph import StateGraph, END
from state.agent_state import AgentState
from nodes.market_analyst import analyze_market
from nodes.competitor_analysis import analyze_competition
from nodes.risk_assessor import assess_risk
from nodes.advisor import advisor
from logging_config import logger


def build_graph():
    """Build and compile the sequential startup-validation LangGraph."""
    try:
        graph_builder = StateGraph(AgentState)

        # Sequential pipeline: each node builds on the outputs of preceding nodes
        graph_builder.add_node("market_analyst", analyze_market(preferred_mode="chat_model"))
        graph_builder.add_node("competitor_analysis", analyze_competition(preferred_mode="chat_model"))
        graph_builder.add_node("risk_assessor", assess_risk(preferred_mode="chat_model"))
        graph_builder.add_node("advisor", advisor)

        graph_builder.set_entry_point("market_analyst")
        graph_builder.add_edge("market_analyst", "competitor_analysis")
        graph_builder.add_edge("competitor_analysis", "risk_assessor")
        graph_builder.add_edge("risk_assessor", "advisor")
        graph_builder.add_edge("advisor", END)

        graph = graph_builder.compile()
        return graph
    except Exception as e:
        logger.exception(f"Error in building graph: {e}")
        return None