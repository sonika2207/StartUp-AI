from langgraph.graph import StateGraph, END
import os
import concurrent.futures
from langchain_core.messages import ToolMessage
from state.agent_state import AgentState
from nodes.market_analyst import analyze_market
from nodes.competitor_analysis import analyze_competition
from nodes.risk_assessor import assess_risk
from nodes.advisor import advisor
from tools.web_search_tool import web_search
from config import REPORTS_PATH, GRAPH_VISUALIZATION_PATH, ANALYSIS_LIST
def run_all_analyses(state: AgentState):
    # Get the inner functions directly, using the chat_model mode to bypass tool routing delays
    m_func = analyze_market(preferred_mode="chat_model")
    c_func = analyze_competition(preferred_mode="chat_model")
    r_func = assess_risk(preferred_mode="chat_model")  
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        f_market = executor.submit(m_func, state)
        f_comp = executor.submit(c_func, state)
        f_risk = executor.submit(r_func, state)       
        res_market = f_market.result()
        res_comp = f_comp.result()
        res_risk = f_risk.result()      
    return {
        "market_analysis": res_market.get("market_analysis"),
        "market_status": res_market.get("market_status"),
        "market_errors": res_market.get("market_errors"),
        "market_duration": res_market.get("market_duration"),    
        "competition_analysis": res_comp.get("competition_analysis"),
        "competition_status": res_comp.get("competition_status"),
        "competition_errors": res_comp.get("competition_errors"),
        "competition_duration": res_comp.get("competition_duration"),      
        "risk_assessment": res_risk.get("risk_assessment"),
        "risk_status": res_risk.get("risk_status"),
        "risk_errors": res_risk.get("risk_errors"),
        "risk_duration": res_risk.get("risk_duration")
    }
def build_graph():
    try:
        graph_builder = StateGraph(AgentState)
        
        # define the nodes
        graph_builder.add_node("run_all_analyses", run_all_analyses)
        graph_builder.add_node("advisor", advisor)
        
        graph_builder.set_entry_point("run_all_analyses")
        graph_builder.add_edge("run_all_analyses", "advisor")
        graph_builder.add_edge("advisor", END)
        
        graph=graph_builder.compile()       # compile the graph
        
        return graph
    except Exception as e:
        print(f"Error in building graph: {e}")
        return None