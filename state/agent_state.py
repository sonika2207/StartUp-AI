from typing import TypedDict, List, Optional
from langchain_core.messages import BaseMessage

# State model for the agent
class AgentState(TypedDict, total=False):
    startup_idea: str
    market_analysis: Optional[str]
    market_status: Optional[str]
    market_errors: Optional[List[str]]
    market_duration: Optional[float]
    
    competition_analysis: Optional[str]
    competition_status: Optional[str]
    competition_errors: Optional[List[str]]
    competition_duration: Optional[float]
    
    risk_assessment: Optional[str]
    risk_status: Optional[str]
    risk_errors: Optional[List[str]]
    risk_duration: Optional[float]
    
    advisor_recommendations: Optional[str]
    advisor_status: Optional[str]
    advisor_errors: Optional[List[str]]
    advisor_duration: Optional[float]
    
    advice: Optional[str]
    messages: List[BaseMessage]