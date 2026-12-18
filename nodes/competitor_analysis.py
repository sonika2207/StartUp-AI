from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.messages import HumanMessage
from pydantic import BaseModel, Field
from typing import Literal, List
from state.agent_state import AgentState
from models.chat_model import llm_with_tools, deterministic_chat_model
from config import COMPETITOR_ANALYSIS_PROMPT_PATH
import os
import re
import json
import time
import httpx
from logging_config import logger
from nodes.utils import compute_retry_wait

PLACEHOLDERS = {
    "not available", "n/a", "na", "unknown", "tbd", "no data",
    "information unavailable", "strengths not available", "weaknesses not available",
    "none", "no strengths", "no weaknesses", "not applicable", "tbd", "unknown competitor"
}

class CompetitorSchema(BaseModel):
    name: str = Field(description="Name of the competitor")
    description: str = Field(description="Detailed description or main features/offerings of the competitor")
    pricing: str = Field(description="Pricing model/cost (e.g. Subscription, Free, or 'Not Available')")
    strengths: List[str] = Field(description="At least 3 key strengths of this competitor. Must not be empty.")
    weaknesses: List[str] = Field(description="At least 3 key weaknesses of this competitor. Must not be empty.")

class CompetitionAnalysisSchema(BaseModel):
    competitors: List[CompetitorSchema] = Field(description="List of direct and indirect competitors")
    key_differentiators: List[str] = Field(description="Key differentiators of the proposed startup")
    strategic_positioning: str = Field(description="Strategic positioning recommendations")

parser = PydanticOutputParser(pydantic_object=CompetitionAnalysisSchema)

def is_placeholder(text: str) -> bool:
    if not text:
        return True
    t_clean = str(text).strip().lower().rstrip(".").rstrip(",")
    return t_clean in PLACEHOLDERS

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
    if "competitors" not in data or not isinstance(data["competitors"], list) or not data["competitors"]:
        return False
    for comp in data["competitors"]:
        if not isinstance(comp, dict):
            return False
        if not comp.get("name") or not str(comp["name"]).strip() or is_placeholder(comp["name"]):
            return False
        if not comp.get("description") or not str(comp["description"]).strip() or is_placeholder(comp["description"]):
            return False
        strengths = comp.get("strengths", [])
        weaknesses = comp.get("weaknesses", [])
        if not isinstance(strengths, list) or len(strengths) < 3 or any(is_placeholder(s) for s in strengths if s):
            return False
        if not isinstance(weaknesses, list) or len(weaknesses) < 3 or any(is_placeholder(w) for w in weaknesses if w):
            return False
    return True

def repair_competitor_dict(data: dict):
    if not isinstance(data, dict):
        return
        
    if "competitors" not in data or not isinstance(data["competitors"], list):
        data["competitors"] = []
        
    for comp in data["competitors"]:
        if not isinstance(comp, dict):
            continue
        if "name" not in comp or not str(comp.get("name", "")).strip() or is_placeholder(comp.get("name")):
            comp["name"] = "Key Competitor"
        if "description" not in comp or not str(comp.get("description", "")).strip() or is_placeholder(comp.get("description")):
            comp["description"] = "Detailed competitor analysis description not available."
        if "pricing" not in comp:
            comp["pricing"] = "Not Available"
            
        # Ensure strengths
        if "strengths" not in comp or not isinstance(comp["strengths"], list):
            comp["strengths"] = []
        comp["strengths"] = [s.strip() for s in comp["strengths"] if s and str(s).strip() and not is_placeholder(s)]
        while len(comp["strengths"]) < 3:
            comp["strengths"].append("Additional market intelligence required")
            
        # Ensure weaknesses
        if "weaknesses" not in comp or not isinstance(comp["weaknesses"], list):
            comp["weaknesses"] = []
        comp["weaknesses"] = [w.strip() for w in comp["weaknesses"] if w and str(w).strip() and not is_placeholder(w)]
        while len(comp["weaknesses"]) < 3:
            comp["weaknesses"].append("Additional market intelligence required")
            
    if "key_differentiators" not in data or not isinstance(data["key_differentiators"], list):
        data["key_differentiators"] = ["Modular offerings", "Agile scaling"]
    if "strategic_positioning" not in data or not isinstance(data["strategic_positioning"], str):
        data["strategic_positioning"] = "Positioning under review."

def analyze_competition(preferred_mode: Literal["chat_model","tools"]="chat_model" ):
    def competition_analyzation(state: AgentState):
        """
        analyzes competition and provide structured insights.
        """
        start_time = time.time()
        errors = []
        status = "success"
        comp_json = ""
        
        if not os.path.exists(COMPETITOR_ANALYSIS_PROMPT_PATH):
            raise ValueError(f"Prompt file not found at {COMPETITOR_ANALYSIS_PROMPT_PATH}. Please check the path and try again.")

        template = open(COMPETITOR_ANALYSIS_PROMPT_PATH).read()
        prompt_template = PromptTemplate(
            input_variables=["startup_idea","market_analysis"],
            template=template,
            partial_variables={"format_instructions": parser.get_format_instructions()}
        )
        raw_chain = prompt_template | deterministic_chat_model
        
        for attempt in range(4):
            try:
                logger.debug(f"Competition Analysis: invocation attempt {attempt + 1}")
                raw_response = raw_chain.invoke({
                    "startup_idea": state["startup_idea"],
                    "market_analysis": state.get("market_analysis") or ""
                })
                raw_text = raw_response.content if hasattr(raw_response, "content") else str(raw_response)
                
                # Raw LLM output log (DEBUG)
                logger.debug(f"Raw Competition LLM output (attempt {attempt + 1}): {raw_text}")
                
                # Boundary extraction and parsing
                parsed_dict = extract_json_block(raw_text)
                
                if not is_valid_dict(parsed_dict):
                    logger.warning(f"Competition validation failed on attempt {attempt + 1}. Attempting repair...")
                    repair_competitor_dict(parsed_dict)
                    status = "validation_failed"
                    errors.append(f"Attempt {attempt + 1}: JSON validation failed, but partial data was repaired.")
                else:
                    status = "success"
                    
                response = CompetitionAnalysisSchema.parse_obj(parsed_dict)
                if hasattr(response, "model_dump_json"):
                    comp_json = response.model_dump_json()
                else:
                    comp_json = response.json()
                break
                
            except (TimeoutError, httpx.TimeoutException) as te:
                logger.exception(f"Timeout occurred during competitor analysis attempt {attempt + 1}")
                errors.append(f"Attempt {attempt + 1} timed out: {str(te)}")
                status = "exception"
                time.sleep(1)
            except Exception as e:
                logger.exception(f"Exception occurred during competitor analysis attempt {attempt + 1}")
                errors.append(f"Attempt {attempt + 1} failed: {str(e)}")
                status = "parsing_failed"
                time.sleep(compute_retry_wait(e))
                
        # Hard fallback if we never succeeded in parsing/validating
        if not comp_json:
            fallback_dict = {
                "competitors": [],
                "key_differentiators": ["Modular offerings", "Agile scaling"],
                "strategic_positioning": "Competition analysis could not be generated."
            }
            comp_json = json.dumps(fallback_dict)
            if status == "success":
                status = "exception"
                
        duration = round(time.time() - start_time, 2)
        
        return {
            "competition_analysis": comp_json,
            "competition_status": status,
            "competition_errors": errors,
            "competition_duration": duration
        }
    return competition_analyzation