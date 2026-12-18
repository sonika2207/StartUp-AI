from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field
from typing import Annotated, Literal
from langchain_core.messages import HumanMessage
from state.agent_state import AgentState
from models.chat_model import llm_with_tools, chat_model
from tools.web_search_tool import web_search
from config import MARKET_ANALYST_PROMPT_PATH
import time
import httpx
from logging_config import logger
from nodes.utils import compute_retry_wait

def analyze_market(preferred_mode: Literal["chat_model", "tools"] = "chat_model"):
    def market_analyzation(state: AgentState) -> AgentState:
        """
        Creates a market analyst agent that can analyze market trends and provide insights.
        """
        start_time = time.time()
        errors = []
        status = "success"
        analysis_result = ""
        messages = []
        
        try:
            template = open(MARKET_ANALYST_PROMPT_PATH).read()
        except FileNotFoundError as fnf:
            logger.exception("Prompt file not found for market analyst")
            return {
                "market_analysis": "Market analysis could not be generated.",
                "market_status": "exception",
                "market_errors": [str(fnf)],
                "market_duration": round(time.time() - start_time, 2)
            }
        
        prompt_template = PromptTemplate(
            input_variables=["startup_idea"],
            template=template,
        )
        if preferred_mode == "chat_model":
            chain = prompt_template | chat_model
        else:
            chain = prompt_template | llm_with_tools
            
        for attempt in range(4):
            try:
                logger.debug(f"Market Analyst: invocation attempt {attempt + 1}")
                response = chain.invoke({"startup_idea": state["startup_idea"]})
                raw_text = response.content if hasattr(response, "content") else str(response)
                logger.debug(f"Raw Market Analyst LLM output (attempt {attempt + 1}): {raw_text[:500]}")
                
                if hasattr(response, "tool_calls") and response.tool_calls:
                    # In tools mode, handle tool routing
                    analysis_result = ""
                    messages = [HumanMessage(state["startup_idea"]), response]
                else:
                    analysis_result = raw_text
                    messages = [HumanMessage(state["startup_idea"]), raw_text]
                
                status = "success"
                break
            except (TimeoutError, httpx.TimeoutException) as te:
                logger.exception(f"Timeout occurred during market analysis attempt {attempt + 1}")
                errors.append(f"Attempt {attempt + 1} timed out: {str(te)}")
                status = "exception"
                time.sleep(1)
            except Exception as e:
                logger.exception(f"Exception occurred during market analysis attempt {attempt + 1}")
                errors.append(f"Attempt {attempt + 1} failed: {str(e)}")
                status = "exception"
                time.sleep(compute_retry_wait(e))
                
        duration = round(time.time() - start_time, 2)
        if not analysis_result and not messages:
            analysis_result = "Market analysis could not be generated."
            
        return {
            "market_analysis": analysis_result,
            "market_status": status,
            "market_errors": errors,
            "market_duration": duration,
            "messages": messages
        }
    return market_analyzation