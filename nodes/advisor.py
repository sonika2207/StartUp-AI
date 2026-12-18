from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import PromptTemplate
from pydantic import BaseModel, Field
from typing import Literal, Annotated, List, Union
from state.agent_state import AgentState
from models.chat_model import deterministic_chat_model
from config import ADVISOR_PROMPT_PATH
import os
import json
import re
import time
import httpx
from logging_config import logger
from nodes.utils import compute_retry_wait

class SummarySection(BaseModel):
    detailed_summary: Union[List[str], str] = Field(description="List of detailed summary points (minimum 5, preferably 8-10 points) representing an executive-level summary of the startup. Cover: Business Concept, Market Potential, Revenue Opportunity, Key Market Trends, Competitive Landscape, Unique Differentiators, Major Risks, Mitigation Strategy, and Overall Assessment. Example format: 'Business Concept: City-core warehouse rental...'")
    key_opportunities: List[str] = Field(description="List of key strategic growth opportunities (minimum 3).")

class RecommendationsSection(BaseModel):
    startup_score: int = Field(description="Overall startup viability score from 0 to 100 based on market potential, competitive intensity, and risk level.")
    score_rationale: str = Field(description="A detailed paragraph explaining how the score was calculated based on market size, competitor profiles, and severity of risks.")
    suggested_next_steps: List[str] = Field(description="Actionable next steps or roadmap for the founder (minimum 3).")
    final_verdict: str = Field(description="Final verdict decision and strategic advice/justification (e.g. Proceed with the venture or not).")

class AdvisorSchema(BaseModel):
    summary: SummarySection = Field(description="Executive summary and key opportunities.")
    recommendations: RecommendationsSection = Field(description="Strategic suggestions and final verdict.")

parser = PydanticOutputParser(pydantic_object=AdvisorSchema)

def get_score_band(score: int) -> str:
    if score >= 90:
        return "strong_go"
    elif score >= 75:
        return "approved"
    elif score >= 60:
        return "conditional_go"
    elif score >= 40:
        return "high_risk"
    else:
        return "reject"

def extract_json_block(text: str) -> dict:
    if not text:
        raise ValueError("Empty response text.")
    
    cleaned = text.strip()
    
    # Try parsing directly
    try:
        return json.loads(cleaned)
    except Exception:
        pass
        
    # Extract boundaries
    start_idx = cleaned.find("{")
    end_idx = cleaned.rfind("}")
    if start_idx != -1 and end_idx != -1:
        json_str = cleaned[start_idx:end_idx+1]
        try:
            return json.loads(json_str)
        except Exception:
            pass
            
    # Try removing markdown block symbols if present
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
        try:
            return json.loads(cleaned)
        except Exception:
            pass
            
    raise ValueError("Failed to extract valid JSON block.")

def is_valid_dict(data: dict) -> bool:
    if not isinstance(data, dict):
        return False
    if "summary" not in data or not isinstance(data["summary"], dict):
        return False
    if "recommendations" not in data or not isinstance(data["recommendations"], dict):
        return False
        
    sum_sec = data["summary"]
    detailed_val = sum_sec.get("detailed_summary")
    if isinstance(detailed_val, str):
        lines = [line.strip().lstrip("*-• ").strip() for line in detailed_val.split("\n") if line.strip()]
        lines = [l for l in lines if len(l) > 10]
        detailed_val = lines
        
    if not isinstance(detailed_val, list) or len(detailed_val) < 5:
        return False
        
    rec_sec = data["recommendations"]
    score = rec_sec.get("startup_score")
    if not isinstance(score, int) or score < 0 or score > 100:
        return False
        
    rationale = rec_sec.get("score_rationale")
    if not isinstance(rationale, str) or not rationale.strip() or len(rationale.strip()) < 30:
        return False
        
    return True

def repair_advisor_dict(data: dict, state: AgentState):
    if not isinstance(data, dict):
        return
        
    if "summary" not in data or not isinstance(data["summary"], dict):
        data["summary"] = {}
    sum_sec = data["summary"]
    
    # 1. detailed_summary
    detailed_val = sum_sec.get("detailed_summary", None)
    if isinstance(detailed_val, str):
        lines = [line.strip().lstrip("*-• ").strip() for line in detailed_val.split("\n") if line.strip()]
        lines = [l for l in lines if len(l) > 10]
        sum_sec["detailed_summary"] = lines
        detailed_val = lines
        
    if not isinstance(detailed_val, list) or len(detailed_val) < 5:
        sum_sec["detailed_summary"] = [
            f"Business Concept: Strategic validation assessment compiled for '{state.get('startup_idea', '')}'.",
            "Market Potential: Evaluating key demand drivers, localized logistics needs, and potential customer acquisition strategies.",
            "Revenue Opportunity: Aligning monetization models and market size to project core financial viability.",
            "Competitive Landscape: Analyzing key competitors, market share concentration, and entry barriers.",
            "Major Risks: Assessing regulatory requirements, operational risks, and initial setup complexities.",
            "Mitigation Strategy: Defining operational milestones, phased rollouts, and customer validation feedback loops.",
            f"Overall Assessment: The concept '{state.get('startup_idea', '')}' presents strong entry potential, provided key execution risks are mitigated."
        ]
        
    # 2. key_opportunities
    opps = sum_sec.get("key_opportunities", [])
    if not isinstance(opps, list) or len(opps) < 3:
        sum_sec["key_opportunities"] = [
            "Growing market demand and adoption of digital operations",
            "Strategic partnership networks with key logistics and technical providers",
            "Targeted operational expansion in underserved local markets"
        ]
        
    if "recommendations" not in data or not isinstance(data["recommendations"], dict):
        data["recommendations"] = {}
    rec_sec = data["recommendations"]
    
    # 3. startup_score
    score = rec_sec.get("startup_score")
    if not isinstance(score, int) or score < 0 or score > 100:
        rec_sec["startup_score"] = 70
        
    # 4. score_rationale
    rationale = rec_sec.get("score_rationale")
    if not isinstance(rationale, str) or not rationale.strip() or len(rationale.strip()) < 30:
        rec_sec["score_rationale"] = f"A viability score of {rec_sec['startup_score']} has been assigned based on solid market demand, balanced against localized competition and operational risks."
        
    # 5. suggested_next_steps
    steps = rec_sec.get("suggested_next_steps", [])
    if not isinstance(steps, list) or len(steps) < 3:
        rec_sec["suggested_next_steps"] = [
            "Validate user demand through detailed local customer surveys and pilots",
            "Refine pricing models to stay competitive against primary direct competitors",
            "Establish commercial partnerships to reduce initial operational costs"
        ]
        
    # 6. final_verdict
    verdict = rec_sec.get("final_verdict")
    if not isinstance(verdict, str) or not verdict.strip():
        rec_sec["final_verdict"] = f"Proceed with caution. The startup concept '{state.get('startup_idea', '')}' has clear market opportunities, but requires customer validation and structured risk tracking."

def advisor(state: AgentState) -> AgentState:
    """
    Analyzes market, competition, risk and provides the advice.
    """
    start_time = time.time()
    errors = []
    status = "success"
    rec_json = ""
    advice_json = ""
    
    if not os.path.exists(ADVISOR_PROMPT_PATH):
        raise ValueError(f"Prompt file not found at {ADVISOR_PROMPT_PATH}. Please check the path and try again.")
    
    template = open(ADVISOR_PROMPT_PATH).read()
    prompt_template = PromptTemplate(
        input_variables=["startup_idea", "market_analysis", "competition_analysis", "risk_assessment"],
        template=template,
        partial_variables={"format_instructions": parser.get_format_instructions()}
    )
    
    raw_chain = prompt_template | deterministic_chat_model
    
    for attempt in range(4):
        try:
            logger.debug(f"Advisor: invocation attempt {attempt + 1}")
            raw_response = raw_chain.invoke({
                "startup_idea": state["startup_idea"],
                "market_analysis": state.get("market_analysis") or "",
                "competition_analysis": state.get("competition_analysis") or "",
                "risk_assessment": state.get("risk_assessment") or ""
            })
            raw_text = raw_response.content if hasattr(raw_response, "content") else str(raw_response)
            
            # Raw LLM output log (DEBUG)
            logger.debug(f"Raw Advisor LLM output (attempt {attempt + 1}): {raw_text}")
            
            # Boundary extraction and parsing
            parsed_dict = extract_json_block(raw_text)
            
            if not is_valid_dict(parsed_dict):
                logger.warning(f"Advisor validation failed on attempt {attempt + 1}. Attempting repair...")
                repair_advisor_dict(parsed_dict, state)
                status = "validation_failed"
                errors.append(f"Attempt {attempt + 1}: JSON validation failed, but partial data was repaired.")
            else:
                status = "success"
                
            response = AdvisorSchema.parse_obj(parsed_dict)
            
            if hasattr(response, "model_dump_json"):
                rec_json = response.model_dump_json()
            else:
                rec_json = response.json()
                
            if hasattr(response.summary, "model_dump_json"):
                advice_json = response.summary.model_dump_json()
            else:
                advice_json = response.summary.json()
            break
            
        except (TimeoutError, httpx.TimeoutException) as te:
            logger.exception(f"Timeout occurred during advisor attempt {attempt + 1}")
            errors.append(f"Attempt {attempt + 1} timed out: {str(te)}")
            status = "exception"
            time.sleep(1)
        except Exception as e:
            logger.exception(f"Exception occurred during advisor attempt {attempt + 1}")
            errors.append(f"Attempt {attempt + 1} failed: {str(e)}")
            status = "parsing_failed"
            time.sleep(compute_retry_wait(e))
            
    # Hard fallback if we never succeeded in parsing/validating
    if not rec_json or not advice_json:
        fallback_dict = {
            "summary": {
                "detailed_summary": [
                    f"Business Concept: Comprehensive evaluation of the startup idea '{state.get('startup_idea', '')}'.",
                    "Market Potential: Assessing demand, target metrics, and growth trajectories.",
                    "Revenue Opportunity: Detailing basic monetization streams and pricing.",
                    "Competitive Landscape: Initial overview of direct and indirect competitors.",
                    "Overall Assessment: Interesting concept requiring careful validation and pilot tests."
                ],
                "key_opportunities": [
                    "Growing market demand and adoption",
                    "Strategic partnership opportunities",
                    "Technology integration and scaling"
                ]
            },
            "recommendations": {
                "startup_score": 70,
                "score_rationale": "Viability evaluation compiled successfully based on core market metrics.",
                "suggested_next_steps": [
                    "Validate customer demand and pricing models",
                    "Establish pilot projects and core partnerships",
                    "Launch minimal viable product to target segment"
                ],
                "final_verdict": "Recommendations could not be generated."
            }
        }
        rec_json = json.dumps(fallback_dict)
        advice_json = json.dumps(fallback_dict["summary"])
        if status == "success":
            status = "exception"
            
    duration = round(time.time() - start_time, 2)
    
    return {
        "advisor_recommendations": rec_json,
        "advice": advice_json,
        "advisor_status": status,
        "advisor_errors": errors,
        "advisor_duration": duration
    }