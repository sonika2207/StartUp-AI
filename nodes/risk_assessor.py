from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.messages import HumanMessage
from pydantic import BaseModel, Field
from typing import Literal, List
from state.agent_state import AgentState
from models.chat_model import deterministic_chat_model
import os
import re
import json
import time
import httpx
from logging_config import logger
from config import RISK_ASSESSOR_PROMPT_PATH
from nodes.utils import compute_retry_wait

class RiskItemSchema(BaseModel):
    title: str = Field(description="Title of the risk (e.g. 'Demand uncertainty')")
    description: str = Field(description="Clear and specific description of the risk")
    severity: str = Field(description="Severity level of the risk (must be exactly 'Low', 'Medium', or 'High')")
    mitigation: str = Field(description="Suggested mitigation strategy")

class RiskCategorySchema(BaseModel):
    category: Literal["Market Risks", "Technical Risks", "Operational Risks", "Regulatory Risks", "Financial Risks"] = Field(description="Category of the risk")
    risks: List[RiskItemSchema] = Field(description="List of risks in this category, minimum 3 per category.")

class RiskAssessorSchema(BaseModel):
    categories: List[RiskCategorySchema] = Field(description="List of risk categories containing specific risks.")

parser = PydanticOutputParser(pydantic_object=RiskAssessorSchema)

VALID_SEVERITIES = {"high risk", "medium risk", "low risk", "high", "medium", "low"}

def is_placeholder(text: str) -> bool:
    if not text:
        return True
    t_clean = str(text).strip().lower().rstrip(".").rstrip(",")
    return t_clean in {"not available", "n/a", "na", "unknown", "tbd", "none", "information unavailable"}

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
    if "categories" not in data or not isinstance(data["categories"], list) or not data["categories"]:
        return False
    for cat in data["categories"]:
        if not isinstance(cat, dict):
            return False
        if cat.get("category") not in {"Market Risks", "Technical Risks", "Operational Risks", "Regulatory Risks", "Financial Risks"}:
            return False
        risks = cat.get("risks", [])
        if not isinstance(risks, list) or len(risks) < 3:
            return False
        for risk in risks:
            if not isinstance(risk, dict):
                return False
            if not risk.get("title") or not str(risk["title"]).strip() or is_placeholder(risk["title"]):
                return False
            if not risk.get("description") or not str(risk["description"]).strip() or is_placeholder(risk["description"]):
                return False
            if not risk.get("mitigation") or not str(risk["mitigation"]).strip() or is_placeholder(risk["mitigation"]):
                return False
            sev = str(risk.get("severity", "")).strip().lower()
            if sev not in VALID_SEVERITIES:
                return False
    return True

def repair_risk_dict(data: dict):
    if not isinstance(data, dict):
        return
        
    if "categories" not in data or not isinstance(data["categories"], list):
        data["categories"] = []
    
    categories_dict = {}
    for cat in data["categories"]:
        if isinstance(cat, dict) and cat.get("category"):
            categories_dict[cat["category"]] = cat
            
    required_categories = ["Market Risks", "Technical Risks", "Operational Risks", "Regulatory Risks", "Financial Risks"]
    repaired_categories = []
    
    for cat_name in required_categories:
        if cat_name in categories_dict:
            cat = categories_dict[cat_name]
        else:
            cat = {"category": cat_name, "risks": []}
            
        if "risks" not in cat or not isinstance(cat["risks"], list):
            cat["risks"] = []
            
        clean_risks = []
        for risk in cat["risks"]:
            if not isinstance(risk, dict):
                continue
            if not risk.get("title") or not str(risk.get("title")).strip() or is_placeholder(risk.get("title")):
                risk["title"] = f"Key {cat_name} Factor"
            if not risk.get("description") or not str(risk.get("description")).strip() or is_placeholder(risk.get("description")):
                risk["description"] = f"Potential risk factor identified in the {cat_name} category."
            if not risk.get("mitigation") or not str(risk.get("mitigation")).strip() or is_placeholder(risk.get("mitigation")):
                risk["mitigation"] = "Standard risk mitigation and monitoring strategies should be applied."
                
            sev = str(risk.get("severity", "Medium")).strip().lower()
            if "high" in sev:
                risk["severity"] = "High Risk"
            elif "low" in sev:
                risk["severity"] = "Low Risk"
            else:
                risk["severity"] = "Medium Risk"
            clean_risks.append(risk)
            
        while len(clean_risks) < 3:
            clean_risks.append({
                "title": f"Additional {cat_name} Consideration",
                "description": f"Ongoing monitoring of secondary risk factors in {cat_name.lower()}.",
                "severity": "Medium Risk",
                "mitigation": "Continuous process improvement and regular validation checks."
            })
        cat["risks"] = clean_risks
        repaired_categories.append(cat)
        
    data["categories"] = repaired_categories

def assess_risk(preferred_mode: Literal["chat_model","tools"]="chat_model"):
    def assessment_risk(state: AgentState) -> AgentState:
        """
        Analyzes risk factors and provide structured insights.
        """
        start_time = time.time()
        errors = []
        status = "success"
        risk_json = ""
        
        if not os.path.exists(RISK_ASSESSOR_PROMPT_PATH):
            raise FileNotFoundError(f"Prompt file not found at {RISK_ASSESSOR_PROMPT_PATH}. Please check the path and try again.")
            
        template = open(RISK_ASSESSOR_PROMPT_PATH).read()
        prompt_template = PromptTemplate(
            input_variables=["startup_idea", "market_analysis", "competition_analysis"],
            template=template,
            partial_variables={"format_instructions": parser.get_format_instructions()}
        )
        
        raw_chain = prompt_template | deterministic_chat_model
        
        for attempt in range(4):
            try:
                logger.debug(f"Risk Assessment: invocation attempt {attempt + 1}")
                raw_response = raw_chain.invoke({
                    "startup_idea": state["startup_idea"],
                    "market_analysis": state.get("market_analysis") or "",
                    "competition_analysis": state.get("competition_analysis") or ""
                })
                raw_text = raw_response.content if hasattr(raw_response, "content") else str(raw_response)
                
                # Raw LLM output log (DEBUG)
                logger.debug(f"Raw Risk Assessment LLM output (attempt {attempt + 1}): {raw_text}")
                
                # Boundary extraction and parsing
                parsed_dict = extract_json_block(raw_text)
                
                if not is_valid_dict(parsed_dict):
                    logger.warning(f"Risk Assessment validation failed on attempt {attempt + 1}. Attempting repair...")
                    repair_risk_dict(parsed_dict)
                    status = "validation_failed"
                    errors.append(f"Attempt {attempt + 1}: JSON validation failed, but partial data was repaired.")
                else:
                    status = "success"
                    
                # Post-process response to ensure Standardized Severity values for UI
                for cat in parsed_dict.get("categories", []):
                    for risk in cat.get("risks", []):
                        sev = str(risk.get("severity", "")).strip().lower()
                        if "high" in sev:
                            risk["severity"] = "High Risk"
                        elif "low" in sev:
                            risk["severity"] = "Low Risk"
                        else:
                            risk["severity"] = "Medium Risk"
                            
                response = RiskAssessorSchema.parse_obj(parsed_dict)
                if hasattr(response, "model_dump_json"):
                    risk_json = response.model_dump_json()
                else:
                    risk_json = response.json()
                break
                
            except (TimeoutError, httpx.TimeoutException) as te:
                logger.exception(f"Timeout occurred during risk assessment attempt {attempt + 1}")
                errors.append(f"Attempt {attempt + 1} timed out: {str(te)}")
                status = "exception"
                time.sleep(1)
            except Exception as e:
                logger.exception(f"Exception occurred during risk assessment attempt {attempt + 1}")
                errors.append(f"Attempt {attempt + 1} failed: {str(e)}")
                status = "parsing_failed"
                time.sleep(compute_retry_wait(e))
                
        # Hard fallback if we never succeeded in parsing/validating
        if not risk_json:
            fallback_dict = {
                "categories": [
                    {
                        "category": cat_name,
                        "risks": [
                            {
                                "title": f"General {cat_name} Considerations",
                                "description": "Risk assessment could not be generated.",
                                "severity": "Medium Risk",
                                "mitigation": "Refer to general assessment recommendations."
                            },
                            {
                                "title": f"Secondary {cat_name} Factors",
                                "description": "Secondary risk evaluation.",
                                "severity": "Low Risk",
                                "mitigation": "Establish basic mitigation protocols."
                            },
                            {
                                "title": f"Tertiary {cat_name} Factors",
                                "description": "Ongoing evaluation required.",
                                "severity": "Low Risk",
                                "mitigation": "Continuous operational monitoring."
                            }
                        ]
                    } for cat_name in ["Market Risks", "Technical Risks", "Operational Risks", "Regulatory Risks", "Financial Risks"]
                ]
            }
            risk_json = json.dumps(fallback_dict)
            if status == "success":
                status = "exception"
                
        duration = round(time.time() - start_time, 2)
        
        return {
            "risk_assessment": risk_json,
            "risk_status": status,
            "risk_errors": errors,
            "risk_duration": duration
        }
    return assessment_risk