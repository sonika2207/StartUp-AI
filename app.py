import streamlit as st
import requests
import re
import json
from config import BASE_URL, DEBUG_MODE

import streamlit as st

st.markdown("""
<style>

/* Hide top-right Streamlit menu (Deploy, Settings, Theme, etc.) */
[data-testid="stToolbar"] {
    display: none !important;
}

/* Hide Streamlit header */
[data-testid="stHeader"] {
    display: none !important;
}

</style>
""", unsafe_allow_html=True)

def render_clean_html(html_str):
    """
    Cleans leading indentation spaces from each line in multi-line HTML strings
    so that Streamlit's markdown parser does not treat them as preformatted code blocks.
    """
    lines = [line.strip() for line in html_str.split("\n")]
    cleaned = "\n".join(lines)
    st.markdown(cleaned, unsafe_allow_html=True)

def clean_text_html_tags(text):
    """
    Replaces literal HTML <br>, <br/>, <br /> tags with newlines to clean markdown output.
    """
    if not text:
        return ""
    cleaned = text
    cleaned = cleaned.replace("<br>", "\n")
    cleaned = cleaned.replace("<br/>", "\n")
    cleaned = cleaned.replace("<br />", "\n")
    return cleaned

def strip_variable_assignments(text):
    """
    Strips raw variable assignments (e.g. risk_assessment = triple-quotes) and surrounding quotes.
    """
    if not text:
        return ""
    cleaned = text.strip()
    
    prefixes = [
        "risk_assessment = \"\"\"",
        "risk_assessment = \"\"",
        "risk_assessment =",
        "market_analysis = \"\"\"",
        "market_analysis =",
        "competition_analysis = \"\"\"",
        "competition_analysis =",
        "advisor_recommendations = \"\"\"",
        "advisor_recommendations =",
        "advice = \"\"\"",
        "advice ="
    ]
    
    for prefix in prefixes:
        if cleaned.lower().startswith(prefix.lower()):
            cleaned = cleaned[len(prefix):].strip()
            
    if cleaned.endswith('"""'):
        cleaned = cleaned[:-3].strip()
    elif cleaned.endswith('""'):
        cleaned = cleaned[:-2].strip()
        
    return cleaned.strip()

def clean_markdown_symbols(text):
    """
    Strips markdown formatting marks (**, *, __, ##, ---) to return clean plain text.
    """
    if not text:
        return ""
    cleaned = text
    cleaned = cleaned.replace("**", "").replace("__", "").replace("##", "").replace("---", "")
    cleaned = cleaned.replace("*", "")
    return cleaned.strip()

def format_list_items_html(items_raw, fallback="Information unavailable"):
    """
    Formatically converts a string (comma/semicolon/newline-separated) or a list
    into a set of <li> elements for clean HTML list rendering.
    """
    if not items_raw:
        return f"<li style='margin-bottom: 4px;'>{fallback}</li>"
    
    if isinstance(items_raw, str):
        items_raw = items_raw.strip()
        if not items_raw or items_raw.lower() in ["not available", "none", "n/a", "information unavailable"]:
            return f"<li style='margin-bottom: 4px;'>{fallback}</li>"
        
        # Split by typical bullet point formats or list delimiters
        if "\n" in items_raw:
            parts = [p.strip().lstrip("-*• ") for p in items_raw.split("\n") if p.strip()]
        elif ";" in items_raw:
            parts = [p.strip() for p in items_raw.split(";") if p.strip()]
        elif ", " in items_raw:
            parts = [p.strip() for p in items_raw.split(",") if p.strip()]
        else:
            parts = [items_raw]
    elif isinstance(items_raw, list):
        parts = [str(p).strip() for p in items_raw if str(p).strip()]
    else:
        parts = [str(items_raw).strip()]
        
    parts = [p for p in parts if p]
    if not parts:
        return f"<li style='margin-bottom: 4px;'>{fallback}</li>"
        
    html = ""
    for p in parts:
        p_clean = clean_markdown_symbols(p)
        html += f"<li style='margin-bottom: 4px;'>{p_clean}</li>"
    return html

def clean_agent_traces(text, fallback_message="No details available."):
    """
    Thoroughly and resiliently scrubs internal AI reasoning, tool calls,
    browser search logs, and JSON payloads from the final displayed contents.
    """
    if not text:
        return fallback_message
        
    lines = text.split("\n")
    cleaned_lines = []
    
    trace_indicators = [
        '{"tool":',
        '{"tool_input":',
        'browser.search',
        'cursor:',
        'id:',
        'loc:',
        'source:',
        '"tool":',
        '"tool_input":',
        '{"query":'
    ]
    
    for line in lines:
        stripped = line.strip()
        
        # Skip lines with trace indicators
        if any(ind in stripped for ind in trace_indicators):
            continue
            
        # Resiliently skip pure structural JSON lines
        if stripped == "{" or stripped == "}" or stripped == "}," or stripped == "{,":
            continue
        if stripped.startswith('"') and stripped.endswith('",') and (':' in stripped):
            continue
            
        cleaned_lines.append(line)
        
    cleaned_text = "\n".join(cleaned_lines).strip()
    
    # Resilient brace matching to strip residual tool JSON chunks
    if "{" in cleaned_text and "}" in cleaned_text:
        if "tool" in cleaned_text or "browser" in cleaned_text or "query" in cleaned_text:
            result_chars = []
            i = 0
            n = len(cleaned_text)
            while i < n:
                if cleaned_text[i] == '{':
                    j = i + 1
                    brace_depth = 1
                    found_match = False
                    while j < n:
                        if cleaned_text[j] == '{':
                            brace_depth += 1
                        elif cleaned_text[j] == '}':
                            brace_depth -= 1
                            if brace_depth == 0:
                                found_match = True
                                break
                        j += 1
                    
                    if found_match:
                        substr = cleaned_text[i:j+1]
                        if any(ind in substr for ind in ["tool", "browser", "query", "id", "loc", "source"]):
                            i = j + 1
                            continue
                
                result_chars.append(cleaned_text[i])
                i += 1
            cleaned_text = "".join(result_chars).strip()
            
    cleaned_text = cleaned_text.replace("```json", "").replace("```", "").strip()
    
    if not cleaned_text or len(cleaned_text) < 10:
        return fallback_message
        
    return cleaned_text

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

def get_recommendation_status_safe(result):
    """
    Safely determine recommendation status programmatically from the startup score.
    """
    fallback_status = "Recommendation Available", "#4F46E5", "rgba(79, 70, 229, 0.1)"
    try:
        rec_data = extract_advisor_recommendation_safe(result)
        score = rec_data.get("startup_score", 70)
        band = get_score_band(score)
        
        if band == "strong_go":
            return f"🟢 Strong Go (Score: {score}/100)", "#10B981", "rgba(16, 185, 129, 0.1)"
        elif band == "approved":
            return f"🟢 Approved (Score: {score}/100)", "#10B981", "rgba(16, 185, 129, 0.1)"
        elif band == "conditional_go":
            return f"🟡 Conditional Go (Score: {score}/100)", "#F59E0B", "rgba(245, 158, 11, 0.1)"
        elif band == "high_risk":
            return f"🟠 High Risk (Score: {score}/100)", "#F97316", "rgba(249, 115, 22, 0.1)"
        else:
            return f"🔴 Reject (Score: {score}/100)", "#EF4444", "rgba(239, 68, 68, 0.1)"
    except Exception:
        return fallback_status

def parse_competitors_safe(comp_text):
    """
    Resilient competitor parser. Supports both JSON parsing (conforming to CompetitionAnalysisSchema)
    and markdown table parsing fallbacks.
    """
    if not comp_text:
        return []
        
    placeholders = {
        "not available", "n/a", "na", "unknown", "tbd", "no data",
        "information unavailable", "strengths not available", "weaknesses not available",
        "none", "no strengths", "no weaknesses", "not applicable", "tbd", "unknown competitor"
    }
    
    def clean_comp_list(items):
        if not items:
            return ["Insufficient market intelligence available"]
        if isinstance(items, str):
            # Split string by newline or comma
            if "\n" in items:
                items_list = [i.strip() for i in items.split("\n") if i.strip()]
            else:
                items_list = [i.strip() for i in items.split(",") if i.strip()]
        elif isinstance(items, list):
            items_list = items
        else:
            items_list = [str(items)]
            
        cleaned = []
        for i in items_list:
            cleaned_item = str(i).strip().lstrip("-*• ")
            t_clean = cleaned_item.lower().rstrip(".").rstrip(",")
            if cleaned_item and t_clean not in placeholders:
                cleaned.append(cleaned_item)
        if not cleaned:
            cleaned = ["Insufficient market intelligence available"]
        return cleaned

    # Attempt 1: JSON Parsing
    try:
        comp_clean = comp_text.strip()
        if comp_clean.startswith("```"):
            comp_clean = re.sub(r"^```(?:json)?\s*", "", comp_clean)
            comp_clean = re.sub(r"\s*```$", "", comp_clean)
        data = json.loads(comp_clean)
        
        # If nested under 'competition_analysis'
        if isinstance(data, dict) and "competition_analysis" in data:
            nested_data = data["competition_analysis"]
            if isinstance(nested_data, str):
                try:
                    nested_data = json.loads(nested_data)
                except Exception:
                    pass
            if isinstance(nested_data, dict):
                data = nested_data
                
        # Case A: Dict with 'competitors' key
        if isinstance(data, dict) and "competitors" in data:
            competitors = []
            for item in data["competitors"]:
                competitors.append({
                    "name": item.get("name", "Key Competitor"),
                    "offering": item.get("description", item.get("offering", "Detailed competitor analysis description not available.")),
                    "pricing": item.get("pricing", "Not Available"),
                    "strengths": clean_comp_list(item.get("strengths", [])),
                    "weaknesses": clean_comp_list(item.get("weaknesses", []))
                })
            return competitors
            
        # Case B: Direct List of competitors
        elif isinstance(data, list):
            competitors = []
            for item in data:
                competitors.append({
                    "name": item.get("name", item.get("competitor", "Key Competitor")),
                    "offering": item.get("description", item.get("offering", item.get("features", "Detailed competitor analysis description not available."))),
                    "pricing": item.get("pricing", "Not Available"),
                    "strengths": clean_comp_list(item.get("strengths", [])),
                    "weaknesses": clean_comp_list(item.get("weaknesses", []))
                })
            return competitors
    except Exception:
        pass

    # Attempt 2: JSON Parsing Fallback (Flat list)
    try:
        json_match = re.search(r"\[\s*\{.*\}\s*\]", comp_text, re.DOTALL)
        if json_match:
            data = json.loads(json_match.group(0))
            competitors = []
            for item in data:
                name = item.get("name", item.get("competitor", "Key Competitor"))
                if not name:
                    name = "Key Competitor"
                offering = item.get("offering", item.get("core_offering", item.get("description", item.get("features", "Detailed competitor analysis description not available."))))
                pricing = item.get("pricing", "Not Available")
                strengths = clean_comp_list(item.get("strengths", []))
                weaknesses = clean_comp_list(item.get("weaknesses", []))
                competitors.append({
                    "name": name,
                    "offering": offering,
                    "pricing": pricing if pricing else "Not Available",
                    "strengths": strengths,
                    "weaknesses": weaknesses
                })
            if competitors:
                return competitors
    except Exception:
        pass

    # Attempt 3: Markdown Table Parsing Fallback
    try:
        lines = [line.strip() for line in comp_text.split("\n") if line.strip().startswith("|")]
        if len(lines) >= 3:
            competitors = []
            for line in lines:
                cells = [c.strip() for c in line.split("|")[1:-1]]
                if not cells or not cells[0]:
                    continue
                    
                # Filter out separation rows and titles
                if cells[0].startswith("---") or "competitor" in cells[0].lower() or "player" in cells[0].lower() or "name" in cells[0].lower():
                    continue
                    
                name = cells[0]
                offering = cells[1] if len(cells) > 1 else "Detailed competitor analysis description not available."
                pricing = cells[2] if len(cells) > 2 else "Not Available"
                strengths = clean_comp_list(cells[3] if len(cells) > 3 else [])
                weaknesses = clean_comp_list(cells[4] if len(cells) > 4 else [])
                
                competitors.append({
                    "name": name,
                    "offering": offering,
                    "pricing": pricing if pricing else "Not Available",
                    "strengths": strengths,
                    "weaknesses": weaknesses
                })
            return competitors if competitors else []
    except Exception:
        pass
    return []

def parse_risks_safe(risk_text):
    """
    Resilient risk parser. Supports structured RiskAssessorSchema JSON parsing, 
    flat JSON lists, and text line fallback formats.
    """
    if not risk_text:
        return []
        
    # Attempt 1: Structured RiskAssessorSchema JSON Parsing
    try:
        risk_clean = risk_text.strip()
        if risk_clean.startswith("```"):
            risk_clean = re.sub(r"^```(?:json)?\s*", "", risk_clean)
            risk_clean = re.sub(r"\s*```$", "", risk_clean)
        data = json.loads(risk_clean)
        if isinstance(data, dict) and "categories" in data:
            risks = []
            severity_map = {
                "high": "High Risk",
                "medium": "Medium Risk",
                "low": "Low Risk"
            }
            for cat in data["categories"]:
                cat_name = cat.get("category", "General Risks")
                for r in cat.get("risks", []):
                    sev = str(r.get("severity", "General Risk")).lower()
                    resolved_sev = "General Risk"
                    for k, v in severity_map.items():
                        if k in sev:
                            resolved_sev = v
                            break
                    risks.append({
                        "title": r.get("title", ""),
                        "explanation": r.get("description", r.get("explanation", "")),
                        "severity": resolved_sev,
                        "mitigation": r.get("mitigation", "")
                    })
            if risks:
                return risks
    except Exception:
        pass

    # Attempt 2: Flat JSON Parsing Fallback
    try:
        json_match = re.search(r"\[\s*\{.*\}\s*\]|\{\s*\"risks\".*\}", risk_text, re.DOTALL)
        if json_match:
            data = json.loads(json_match.group(0))
            if isinstance(data, dict):
                if "risks" in data:
                    data = data["risks"]
                else:
                    data = [data]
            
            risks_list = []
            for item in data:
                title = item.get("title", item.get("name", ""))
                if not title:
                    continue
                explanation = item.get("description", item.get("explanation", ""))
                severity = item.get("severity", "General Risk")
                if "high" in severity.lower():
                    severity = "High Risk"
                elif "medium" in severity.lower():
                    severity = "Medium Risk"
                elif "low" in severity.lower():
                    severity = "Low Risk"
                else:
                    severity = "General Risk"
                mitigation = item.get("mitigation", "")
                risks_list.append({
                    "title": title,
                    "explanation": explanation,
                    "severity": severity,
                    "mitigation": mitigation
                })
            if risks_list:
                return risks_list
    except Exception:
        pass

    # Attempt 3: Bullet/Line-by-line Parsing (supporting Multi-line and Inline)
    try:
        lines = risk_text.split("\n")
        risks = []
        current_risk = None
        
        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
                
            is_new_risk = False
            # Detect new risk by bullet points
            if (stripped.startswith("-") or stripped.startswith("*") or re.match(r"^\d+\.", stripped)) and "**" in stripped:
                is_new_risk = True
            elif stripped.startswith("- **") or stripped.startswith("* **"):
                is_new_risk = True
                
            if is_new_risk:
                if current_risk:
                    # Parse the previous risk for inline values before adding
                    if current_risk["explanation"]:
                        desc = current_risk["explanation"]
                        desc_lower = desc.lower()
                        # Extract severity inline if present
                        if "severity" in desc_lower:
                            sev_match = re.search(r"severity:\s*([a-zA-Z\s]+)", desc, re.IGNORECASE)
                            if sev_match:
                                sev_val = sev_match.group(1).strip().lower()
                                if "high" in sev_val:
                                    current_risk["severity"] = "High Risk"
                                elif "medium" in sev_val:
                                    current_risk["severity"] = "Medium Risk"
                                elif "low" in sev_val:
                                    current_risk["severity"] = "Low Risk"
                        # Extract mitigation inline if present
                        if "mitigation" in desc_lower:
                            mit_match = re.search(r"mitigation:\s*(.*)", desc, re.IGNORECASE)
                            if mit_match:
                                current_risk["mitigation"] = mit_match.group(1).strip()
                                # Clean explanation of mitigation/severity traces
                                desc_clean = desc[:mit_match.start()].strip()
                                sev_start = desc_clean.lower().find("severity")
                                if sev_start != -1:
                                    desc_clean = desc_clean[:sev_start].strip()
                                current_risk["explanation"] = desc_clean.rstrip("-: \t,;").strip()
                                
                    risks.append(current_risk)
                
                title = ""
                desc = ""
                first_bold_end = stripped.find("**")
                if first_bold_end != -1:
                    second_bold_end = stripped.find("**", first_bold_end + 2)
                    if second_bold_end != -1:
                        title = stripped[first_bold_end+2:second_bold_end].strip()
                        desc = stripped[second_bold_end+2:].strip().lstrip("–-:\t ").strip()
                
                if not title:
                    title = stripped.lstrip("-* 0123456789.").strip()
                    
                current_risk = {
                    "title": title,
                    "explanation": desc,
                    "severity": "General Risk",
                    "mitigation": ""
                }
            else:
                if current_risk:
                    stripped_lower = stripped.lower()
                    if "severity" in stripped_lower:
                        if "high" in stripped_lower:
                            current_risk["severity"] = "High Risk"
                        elif "medium" in stripped_lower:
                            current_risk["severity"] = "Medium Risk"
                        elif "low" in stripped_lower:
                            current_risk["severity"] = "Low Risk"
                    elif "mitigation" in stripped_lower:
                        parts = stripped.split(":", 1)
                        if len(parts) > 1:
                            current_risk["mitigation"] = parts[1].strip()
                        else:
                            current_risk["mitigation"] = stripped.lstrip("-* ").strip()
                    else:
                        cleaned_line = stripped.lstrip("-* ").strip()
                        if cleaned_line and not cleaned_line.startswith("|"):
                            if current_risk["explanation"]:
                                current_risk["explanation"] += " " + cleaned_line
                            else:
                                current_risk["explanation"] = cleaned_line
                                
        if current_risk:
            # Inline processing for final risk
            if current_risk["explanation"]:
                desc = current_risk["explanation"]
                desc_lower = desc.lower()
                if "severity" in desc_lower:
                    sev_match = re.search(r"severity:\s*([a-zA-Z\s]+)", desc, re.IGNORECASE)
                    if sev_match:
                        sev_val = sev_match.group(1).strip().lower()
                        if "high" in sev_val:
                            current_risk["severity"] = "High Risk"
                        elif "medium" in sev_val:
                            current_risk["severity"] = "Medium Risk"
                        elif "low" in sev_val:
                            current_risk["severity"] = "Low Risk"
                if "mitigation" in desc_lower:
                    mit_match = re.search(r"mitigation:\s*(.*)", desc, re.IGNORECASE)
                    if mit_match:
                        current_risk["mitigation"] = mit_match.group(1).strip()
                        desc_clean = desc[:mit_match.start()].strip()
                        sev_start = desc_clean.lower().find("severity")
                        if sev_start != -1:
                            desc_clean = desc_clean[:sev_start].strip()
                        current_risk["explanation"] = desc_clean.rstrip("-: \t,;").strip()
            risks.append(current_risk)
            
        # Attempt 4: Paragraph Fallback parsing
        if not risks:
            paragraphs = [p.strip() for p in risk_text.split("\n\n") if p.strip()]
            for p in paragraphs:
                p_lower = p.lower()
                if any(h in p_lower for h in ["market risks", "technical risks", "operational risks", "regulatory risks", "financial risks"]):
                    continue
                p_lines = [l.strip() for l in p.split("\n") if l.strip()]
                if not p_lines:
                    continue
                title = p_lines[0].lstrip("-* ").strip()
                explanation_lines = []
                severity = "General Risk"
                mitigation = ""
                
                for l in p_lines[1:]:
                    l_lower = l.lower()
                    if "severity" in l_lower:
                        if "high" in l_lower:
                            severity = "High Risk"
                        elif "medium" in l_lower:
                            severity = "Medium Risk"
                        elif "low" in l_lower:
                            severity = "Low Risk"
                    elif "mitigation" in l_lower:
                        parts = l.split(":", 1)
                        if len(parts) > 1:
                            mitigation = parts[1].strip()
                        else:
                            mitigation = l.lstrip("-* ").strip()
                    else:
                        explanation_lines.append(l.lstrip("-* ").strip())
                        
                risks.append({
                    "title": title,
                    "explanation": " ".join(explanation_lines),
                    "severity": severity,
                    "mitigation": mitigation
                })
                
        # Post-process all parsed risks to ensure both description and explanation exist
        for r in risks:
            desc = r.get("description") or r.get("explanation") or ""
            r["description"] = desc
            r["explanation"] = desc
        return risks if risks else []
    except Exception:
        return []

def extract_high_level_verdict(text):
    """
    Filters list items, headings, and roadmaps to return only the raw executive verdict.
    """
    if not text:
        return ""
    lines = text.split("\n")
    verdict_lines = []
    for line in lines:
        stripped = line.strip()
        stripped_lower = stripped.lower()
        if (stripped.startswith("-") or stripped.startswith("*") or re.match(r"^\d+\.", stripped)) and len(verdict_lines) > 2:
            continue
        if any(h in stripped_lower for h in ["next steps", "opportunities", "suggested next steps", "quick-start"]):
            continue
        verdict_lines.append(line)
    
    return "\n".join(verdict_lines).strip()

def extract_list_items_safe(text, keyword):
    """
    Safely extract list items under a keyword section.
    """
    try:
        items = []
        text_lower = text.lower()
        idx = text_lower.find(keyword.lower())
        if idx == -1:
            return None
        
        section = text[idx:]
        lines = section.split("\n")[1:]
        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.startswith("#") or stripped.startswith("---"):
                break
            if stripped.startswith("-") or stripped.startswith("*"):
                cleaned = stripped.lstrip("-* ").strip()
                if cleaned:
                    items.append(cleaned)
            elif re.match(r"^\d+\.", stripped):
                cleaned = re.sub(r"^\d+\.\s*", "", stripped).strip()
                if cleaned:
                    items.append(cleaned)
        return items[:4] if items else None
    except Exception:
        return None

def extract_summary_section_safe(data):
    """
    Safely extract summary section fields from the API result.
    Conforms to:
    {
       "detailed_summary": [...],
       "key_opportunities": [...]
    }
    """
    fallback = {
        "detailed_summary": [],
        "key_opportunities": []
    }
    try:
        # Check advice field first
        advice = data.get("advice", "")
        if advice:
            # Check if advice is a JSON string containing the summary fields
            advice_str = str(advice).strip()
            if advice_str.startswith("```"):
                advice_str = re.sub(r"^```(?:json)?\s*", "", advice_str)
                advice_str = re.sub(r"\s*```$", "", advice_str)
            try:
                parsed = json.loads(advice_str)
                if isinstance(parsed, dict):
                    # Check if nested under "summary"
                    if "summary" in parsed:
                        parsed = parsed["summary"]
                    detailed_val = parsed.get("detailed_summary", [])
                    if isinstance(detailed_val, str):
                        detailed_val = [line.strip().lstrip("*-• ").strip() for line in detailed_val.split("\n") if line.strip()]
                        detailed_val = [l for l in detailed_val if len(l) > 10]
                    return {
                        "detailed_summary": detailed_val,
                        "key_opportunities": parsed.get("key_opportunities", fallback["key_opportunities"])
                    }
            except Exception:
                pass
                
        # If advice is not JSON, check advisor_recommendations
        rec = data.get("advisor_recommendations", "")
        if rec:
            rec_str = str(rec).strip()
            if rec_str.startswith("```"):
                rec_str = re.sub(r"^```(?:json)?\s*", "", rec_str)
                rec_str = re.sub(r"\s*```$", "", rec_str)
            try:
                parsed = json.loads(rec_str)
                if isinstance(parsed, dict):
                    if "summary" in parsed:
                        summary_data = parsed["summary"]
                        detailed_val = summary_data.get("detailed_summary", [])
                        if isinstance(detailed_val, str):
                            detailed_val = [line.strip().lstrip("*-• ").strip() for line in detailed_val.split("\n") if line.strip()]
                            detailed_val = [l for l in detailed_val if len(l) > 10]
                        return {
                            "detailed_summary": detailed_val,
                            "key_opportunities": summary_data.get("key_opportunities", fallback["key_opportunities"])
                        }
            except Exception:
                pass
                
        # If no JSON found, advice is plain text, use it as detailed summary (convert to list)
        if advice and isinstance(advice, str) and not advice.strip().startswith("{"):
            raw_lines = [line.strip().lstrip("*-• ").strip() for line in advice.split("\n") if line.strip()]
            raw_lines = [l for l in raw_lines if len(l) > 10]
            if raw_lines:
                fallback["detailed_summary"] = raw_lines
            else:
                fallback["detailed_summary"] = [advice]
        return fallback
    except Exception:
        return fallback

def extract_advisor_recommendation_safe(data):
    """
    Safely extract the advisor recommendations section fields.
    Conforms to:
    {
       "startup_score": int,
       "score_rationale": "...",
       "suggested_next_steps": [...],
       "final_verdict": "..."
    }
    """
    fallback = {
        "startup_score": 70,
        "score_rationale": "Viability evaluation compiled successfully based on core market metrics.",
        "suggested_next_steps": [],
        "final_verdict": "Recommendation Available"
    }
    try:
        rec = data.get("advisor_recommendations", "")
        if not rec:
            return fallback

        if isinstance(rec, dict):
            parsed = rec
        else:
            rec_str = str(rec).strip()
            if rec_str.startswith("```"):
                rec_str = re.sub(r"^```(?:json)?\s*", "", rec_str)
                rec_str = re.sub(r"\s*```$", "", rec_str)
            parsed = json.loads(rec_str)
            
        # Check if nested under "recommendations"
        if isinstance(parsed, dict) and "recommendations" in parsed:
            parsed = parsed["recommendations"]
            
        return {
            "startup_score": int(parsed.get("startup_score", fallback["startup_score"])),
            "score_rationale": parsed.get("score_rationale", fallback["score_rationale"]),
            "suggested_next_steps": parsed.get("suggested_next_steps", parsed.get("next_steps", fallback["suggested_next_steps"])),
            "final_verdict": parsed.get("final_verdict", parsed.get("verdict", fallback["final_verdict"]))
        }
    except Exception:
        return fallback
def extract_json_block(text):
    """Extract the JSON substring between the first '{' and the last '}' from the given text."""
    if not text:
        return ""
    start = text.find('{')
    end = text.rfind('}')
    if start != -1 and end != -1 and end > start:
        return text[start:end+1]
    return text


def main():
    st.set_page_config(
        page_title="SparkIQ - AI Startup Validation",
        layout="centered",
        initial_sidebar_state="collapsed",
        page_icon="🚀"
    )
    
    # Inject Custom CSS for dark glassmorphism SaaS experience
    st.markdown("""
    <style>
    /* Custom Theme Rules */
    html, body, [data-testid="stAppViewContainer"] {
        background-color: #050816 !important;
        background-image: 
            radial-gradient(at 0% 0%, rgba(79, 70, 229, 0.08) 0px, transparent 50%),
            radial-gradient(at 100% 100%, rgba(124, 58, 237, 0.08) 0px, transparent 50%) !important;
        color: #FFFFFF !important;
        font-family: 'Inter', 'Segoe UI', 'Arial', sans-serif !important;
        line-height: 1.8 !important;
    }
    
    [data-testid="stHeader"] {
        background: transparent !important;
    }
    
    /* Layout constraints */
    .main .block-container {
        max-width: 1200px !important;
        padding-top: 2rem !important;
        padding-bottom: 5rem !important;
    }
    
    .element-container {
        margin-bottom: 1.5rem !important;
    }
    
    /* Glassmorphism styling for text area input container */
    div[data-testid="stTextArea"] {
        background: rgba(17, 25, 40, 0.85) !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 24px !important;
        padding: 26px !important;
        backdrop-filter: blur(20px) !important;
        -webkit-backdrop-filter: blur(20px) !important;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.4) !important;
    }
    
    div[data-testid="stTextArea"] label {
        color: #FFFFFF !important;
        font-family: 'Inter', sans-serif !important;
        font-size: 16px !important;
        font-weight: 600 !important;
        margin-bottom: 12px !important;
    }
    
    div[data-testid="stTextArea"] textarea {
        background-color: rgba(5, 8, 22, 0.4) !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 12px !important;
        color: #FFFFFF !important;
        font-family: 'Inter', sans-serif !important;
        font-size: 15px !important;
        padding: 14px !important;
        line-height: 1.6 !important;
    }
    
    div[data-testid="stTextArea"] textarea:focus {
        border-color: #7C3AED !important;
        box-shadow: 0 0 15px rgba(124, 58, 237, 0.3) !important;
    }
    
    /* Analyze Button Custom Styling */
    div.stButton > button {
        background: linear-gradient(135deg, #4F46E5, #7C3AED) !important;
        color: #FFFFFF !important;
        border: none !important;
        height: 52px !important;
        border-radius: 16px !important;
        font-family: 'Inter', sans-serif !important;
        font-size: 16px !important;
        font-weight: 600 !important;
        width: 100% !important;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
        box-shadow: 0 4px 15px rgba(79, 70, 229, 0.2) !important;
        margin-top: 10px !important;
    }
    
    div.stButton > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 0 30px rgba(124, 58, 237, 0.5) !important;
        color: #FFFFFF !important;
        border: none !important;
    }
    
    div.stButton > button:active {
        transform: translateY(0px) !important;
    }
    
    /* Tabs custom styling */
    button[role="tab"] {
        font-family: 'Inter', sans-serif !important;
        font-size: 15px !important;
        font-weight: 600 !important;
        color: #94A3B8 !important;
        background-color: transparent !important;
        border: none !important;
        padding: 12px 24px !important;
        transition: all 0.3s ease !important;
    }
    
    button[role="tab"][aria-selected="true"] {
        color: #FFFFFF !important;
        border-bottom: 2px solid #7C3AED !important;
    }
    
    button[role="tab"]:hover {
        color: #FFFFFF !important;
    }
    
    div[data-testid="stTabContent"] {
        background: rgba(11, 17, 32, 0.85) !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 24px !important;
        padding: 30px !important;
        margin-top: 15px !important;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3) !important;
        backdrop-filter: blur(16px) !important;
    }
    
    /* Keyframes for progress loader */
    @keyframes loader-glide {
        0% { left: -100%; }
        100% { left: 100%; }
    }
    </style>
    """, unsafe_allow_html=True)
    
    # 1. Hero Section
    render_clean_html("""
    <div style="text-align: center; padding: 40px 0 30px 0;">
        <div style="font-size: 24px; font-weight: 700; color: #94A3B8; letter-spacing: 0.1em; text-transform: uppercase; margin-bottom: 10px; font-family: 'Inter', sans-serif;">🚀 SparkIQ</div>
        <h1 style="font-size: 56px; font-weight: 800; background: linear-gradient(90deg, #4F46E5, #7C3AED, #06B6D4); -webkit-background-clip: text; -webkit-text-fill-color: transparent; margin-bottom: 20px; font-family: 'Inter', sans-serif; line-height: 1.2;">AI-Powered Startup Validation Platform</h1>
        <p style="font-size: 18px; color: #94A3B8; max-width: 800px; margin: 0 auto; line-height: 1.8; font-family: 'Inter', sans-serif;">
            Validate startup ideas using AI-powered market intelligence, competitor research, risk analysis, and strategic recommendations.
        </p>
    </div>
    """)
    
    # 2. Startup Input Card
    idea = st.text_area(
        label="Describe your startup idea...",
        placeholder="Example: AI-powered warehouse rental platform connecting businesses with unused storage spaces.",
        height=180
    )
    
    if st.button("🚀 Analyze Startup"):
        if idea:
            # Active loading state representation (Real Spinner & Progress Indicator)
            loading_placeholder = st.empty()
            
            loading_html = """
            <div style="background: rgba(17, 25, 40, 0.85); border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 24px; padding: 40px 30px; text-align: center; backdrop-filter: blur(20px); margin-bottom: 30px; box-shadow: 0 10px 30px rgba(0,0,0,0.5);">
                <div style="font-size: 22px; font-weight: 600; color: #FFFFFF; margin-bottom: 20px; font-family: 'Inter', sans-serif;">🤖 SparkIQ AI Agents Analyzing Startup Idea...</div>
                <div style="background: rgba(255, 255, 255, 0.05); border-radius: 10px; height: 6px; overflow: hidden; position: relative; margin: 0 auto 25px auto; max-width: 400px;">
                    <div style="background: linear-gradient(90deg, #4F46E5, #7C3AED); height: 100%; width: 50%; position: absolute; border-radius: 10px; animation: loader-glide 1.5s infinite linear;"></div>
                </div>
                <p style="color: #94A3B8; font-size: 14px; font-family: 'Inter', sans-serif; max-width: 600px; margin: 0 auto; line-height: 1.6;">
                    Our AI validation pipeline is collecting real-time competitor structures, running risk evaluations, compiling target segments, and preparing strategic advisory parameters. Please wait a moment.
                </p>
            </div>
            """
            
            loading_placeholder_lines = [line.strip() for line in loading_html.split("\n")]
            loading_placeholder.markdown("\n".join(loading_placeholder_lines), unsafe_allow_html=True)
            
            try:
                # Perform the blocking POST API validation call
                api_url = f"{BASE_URL.rstrip('/')}/validate"
                result = requests.post(api_url, json={"startup_idea": idea})
                
                # Clear the loader once request finishes
                loading_placeholder.empty()
                
                if result.status_code == 200:
                    result = result.json()
                    
                    # 1. Clean HTML <br> tags from all text variables
                    for k in ["market_analysis", "competition_analysis", "risk_assessment", "advice", "advisor_recommendations"]:
                        if k in result:
                            if k != "competition_analysis":
                                result[k] = clean_text_html_tags(result[k])
                            
                    # 2. Strip variable assignments (leaking variables)
                    for k in ["market_analysis", "competition_analysis", "risk_assessment", "advice", "advisor_recommendations"]:
                        if k in result:
                            if k != "competition_analysis":
                                result[k] = strip_variable_assignments(result[k])
                    
                    # 3. Apply trace scrubbing to raw analysis blocks
                    result["market_analysis"] = clean_agent_traces(result.get("market_analysis", ""), "No structured market analysis available.")
                    # Keep competition_analysis raw! No in-place scrubbing.
                    result["risk_assessment"] = clean_agent_traces(result.get("risk_assessment", ""), "No risk assessment available.")
                    result["advice"] = clean_agent_traces(result.get("advice", ""), "No strategic advice available.")
                    result["advisor_recommendations"] = clean_agent_traces(result.get("advisor_recommendations", ""), "Recommendations could not be generated.")
                    
                    st.success("Analysis Complete!")
                    
                    
                    # 5. Detailed Analysis Tabs
                    tab_summary, tab_market, tab_comp, tab_risks, tab_recs = st.tabs([
                        "📋 Summary", 
                        "📊 Market Analysis", 
                        "⚔️ Competition", 
                        "🛡️ Risks", 
                        "💡 Recommendations"
                    ])
                    
                    with tab_summary:
                        st.markdown("### 📋 Executive Summary")
                        summary_data = extract_summary_section_safe(result)
                        detailed_sum_list = summary_data.get("detailed_summary", [])
                        
                        if result.get("advisor_status") in ["parsing_failed", "exception"] and not detailed_sum_list:
                            st.info("Market analysis could not be generated. Recommendations could not be generated.")
                        else:
                            # Generate detailed summary bullet points HTML
                            detailed_summary_html = ""
                            if detailed_sum_list and isinstance(detailed_sum_list, list):
                                for point in detailed_sum_list:
                                    point_str = str(point).strip()
                                    if ":" in point_str:
                                        parts = point_str.split(":", 1)
                                        category = parts[0].strip()
                                        desc = parts[1].strip()
                                        category_clean = clean_markdown_symbols(category)
                                        desc_clean = clean_markdown_symbols(desc)
                                        detailed_summary_html += f"<li style='margin-bottom: 8px; color: #E2E8F0;'><strong style='color: #FFFFFF;'>{category_clean}:</strong> {desc_clean}</li>"
                                    else:
                                        point_clean = clean_markdown_symbols(point_str)
                                        detailed_summary_html += f"<li style='margin-bottom: 8px; color: #E2E8F0;'>{point_clean}</li>"
                            else:
                                detailed_summary_html = "<li style='color: #E2E8F0;'>Detailed summary under review.</li>"
                                
                            opps_list = summary_data.get("key_opportunities", [])
                            opps_html = ""
                            if opps_list and isinstance(opps_list, list):
                                for op in opps_list:
                                    op_clean = clean_markdown_symbols(str(op))
                                    opps_html += f"<li style='margin-bottom: 6px; color: #E2E8F0;'>{op_clean}</li>"
                            else:
                                opps_html = "<li style='color: #E2E8F0;'>Opportunities details under review.</li>"
                                
                            summary_html = f"""
                            <div style="background: rgba(17, 25, 40, 0.5); border: 1px solid rgba(255, 255, 255, 0.06); border-radius: 20px; padding: 25px; margin-bottom: 20px; font-family: 'Inter', sans-serif;">
                                <div style="margin-bottom: 25px;">
                                    <h4 style="color: #FFFFFF; font-size: 16px; font-weight: 700; margin-top: 0; margin-bottom: 8px; text-transform: uppercase; letter-spacing: 0.05em; color: #7C3AED;">Detailed Summary</h4>
                                    <ul style="margin: 0; padding-left: 20px; font-size: 14px; color: #E2E8F0; line-height: 1.7;">
                                        {detailed_summary_html}
                                    </ul>
                                </div>
                                <div style="border-top: 1px solid rgba(255,255,255,0.05); padding-top: 20px;">
                                    <h4 style="color: #FFFFFF; font-size: 16px; font-weight: 700; margin-top: 0; margin-bottom: 8px; text-transform: uppercase; letter-spacing: 0.05em; color: #7C3AED;">Key Opportunities</h4>
                                    <ul style="margin: 0; padding-left: 20px; font-size: 14px; color: #94A3B8; line-height: 1.7;">
                                        {opps_html}
                                    </ul>
                                </div>
                            </div>
                            """
                            render_clean_html(summary_html)
                            
                        if DEBUG_MODE:
                            errors = result.get("advisor_errors", [])
                            if errors:
                                with st.expander("🔍 Advisor Node Debug Info (Errors & Warnings)", expanded=False):
                                    for err in errors:
                                        st.write(f"- {err}")
                                        
                    with tab_market:
                        st.markdown("### 📊 Market Analysis")
                        m_analysis = result.get("market_analysis", "")
                        if result.get("market_status") in ["parsing_failed", "exception"] or not m_analysis or "could not be generated" in m_analysis.lower():
                            st.info("Market analysis could not be generated.")
                        else:
                            st.markdown(m_analysis, unsafe_allow_html=True)
                            
                        if DEBUG_MODE:
                            errors = result.get("market_errors", [])
                            if errors:
                                with st.expander("🔍 Market Node Debug Info (Errors & Warnings)", expanded=False):
                                    for err in errors:
                                        st.write(f"- {err}")
                                        
                    with tab_comp:
                        st.markdown("### ⚔️ Competitor Analysis")
                        raw_comp_data = result.get("competition_analysis", "")
                        comp_json = extract_json_block(str(raw_comp_data))
                        comps = parse_competitors_safe(comp_json)
                        
                        if result.get("competition_status") in ["parsing_failed", "exception"] or not comps:
                            st.info("Competition analysis could not be generated.")
                        else:
                            st.markdown("<div style='margin-bottom: 20px;'></div>", unsafe_allow_html=True)
                            for i in range(0, len(comps), 2):
                                pair = comps[i:i+2]
                                cols = st.columns(2)
                                for idx, comp in enumerate(pair):
                                    with cols[idx]:
                                        comp_name = clean_markdown_symbols(comp['name'])
                                        comp_offering = clean_markdown_symbols(comp['offering'])
                                        comp_pricing = clean_markdown_symbols(comp['pricing'])
                                        
                                        strengths_block = ""
                                        if comp['strengths'] and str(comp['strengths']).lower().strip() not in ["", "not available", "none", "n/a", "information unavailable", "strengths not available"]:
                                            comp_strengths_html = format_list_items_html(comp['strengths'], "")
                                            if comp_strengths_html:
                                                strengths_block = f"""
                                                <div style="color: #E2E8F0; font-size: 13px; margin-bottom: 12px; line-height: 1.5;">
                                                    <b>✨ Strengths:</b>
                                                    <ul style="margin: 4px 0 0 0; padding-left: 18px;">
                                                        {comp_strengths_html}
                                                    </ul>
                                                </div>
                                                """
                                                
                                        weaknesses_block = ""
                                        if comp['weaknesses'] and str(comp['weaknesses']).lower().strip() not in ["", "not available", "none", "n/a", "information unavailable", "weaknesses not available"]:
                                            comp_weaknesses_html = format_list_items_html(comp['weaknesses'], "")
                                            if comp_weaknesses_html:
                                                weaknesses_block = f"""
                                                <div style="color: #E2E8F0; font-size: 13px; margin-bottom: 18px; line-height: 1.5;">
                                                    <b>⚠️ Weaknesses:</b>
                                                    <ul style="margin: 4px 0 0 0; padding-left: 18px;">
                                                        {comp_weaknesses_html}
                                                    </ul>
                                                </div>
                                                """
                                         
                                        card_html = f"""
                                        <div style="background: rgba(255, 255, 255, 0.02); border: 1px solid rgba(255, 255, 255, 0.06); border-radius: 20px; padding: 22px; margin-bottom: 20px; height: 100%; display: flex; flex-direction: column; justify-content: space-between; font-family: 'Inter', sans-serif;">
                                            <div>
                                                <h3 style="color: #FFFFFF; font-size: 18px; margin-top: 0; margin-bottom: 8px; font-weight: 700; font-family: 'Inter', sans-serif;">🏢 {comp_name}</h3>
                                                <p style="color: #94A3B8; font-size: 13px; font-style: italic; margin-bottom: 15px; line-height: 1.4;">{comp_offering}</p>
                                                {strengths_block}
                                                {weaknesses_block}
                                            </div>
                                            <div style="color: #10B981; font-weight: 700; font-size: 13px; background: rgba(16, 185, 129, 0.06); padding: 8px 12px; border-radius: 10px; text-align: center; border: 1px solid rgba(16, 185, 129, 0.15); margin-top: auto; font-family: 'Inter', sans-serif;">
                                                {comp_pricing}
                                            </div>
                                        </div>
                                        """
                                        render_clean_html(card_html)
                                        
                        if DEBUG_MODE:
                            errors = result.get("competition_errors", [])
                            if errors:
                                with st.expander("🔍 Competition Node Debug Info (Errors & Warnings)", expanded=False):
                                    for err in errors:
                                        st.write(f"- {err}")
                                        
                    with tab_risks:
                        st.markdown("### 🛡️ Risk Assessment")
                        risks = parse_risks_safe(result.get("risk_assessment", ""))
                        if result.get("risk_status") in ["parsing_failed", "exception"] or not risks:
                            st.info("Risk assessment could not be generated.")
                        else:
                            high_risks = [r for r in risks if r["severity"] == "High Risk"]
                            med_risks = [r for r in risks if r["severity"] == "Medium Risk"]
                            low_risks = [r for r in risks if r["severity"] == "Low Risk"]
                            gen_risks = [r for r in risks if r["severity"] == "General Risk"]
 
                            def render_risk_group(group_title, group_list, border_color, bg_color, badge):
                                if group_list:
                                    st.markdown(f"#### {badge} {group_title}")
                                    st.markdown("<hr style='border: 1px solid rgba(255,255,255,0.08); margin: 8px 0 18px 0;'>", unsafe_allow_html=True)
                                    for r in group_list:
                                        risk_title = clean_markdown_symbols(r['title'])
                                        risk_explanation = clean_markdown_symbols(r['explanation'])
                                        risk_severity = r['severity']
                                        risk_mitigation = clean_markdown_symbols(r['mitigation'])
 
                                        mitigation_html = f"""
                                        <div style="margin-top: 10px; border-top: 1px solid rgba(255,255,255,0.06); padding-top: 10px;">
                                            <span style="color: #94A3B8; font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; display: block; margin-bottom: 2px;">Mitigation Strategy</span>
                                            <p style="font-size: 13px; color: #E2E8F0; line-height: 1.6; margin: 0;">{risk_mitigation}</p>
                                        </div>
                                        """ if risk_mitigation else ''
 
                                        risk_html = f"""
                                        <div style="border-left: 5px solid {border_color}; background: {bg_color}; border-top: 1px solid rgba(255,255,255,0.04); border-right: 1px solid rgba(255,255,255,0.04); border-bottom: 1px solid rgba(255,255,255,0.04); border-radius: 16px; padding: 20px; margin-bottom: 15px; font-family: 'Inter', sans-serif;">
                                            <div style="font-size: 16px; font-weight: 700; color: #FFFFFF; margin-bottom: 12px;">⚠️ {risk_title}</div>
                                            <div style="margin-bottom: 10px;">
                                                <span style="color: #94A3B8; font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; display: block; margin-bottom: 2px;">Description</span>
                                                <p style="font-size: 13px; color: #E2E8F0; line-height: 1.6; margin: 0;">{risk_explanation}</p>
                                            </div>
                                            <div style="margin-bottom: 10px;">
                                                <span style="color: #94A3B8; font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; display: block; margin-bottom: 2px;">Severity</span>
                                                <span style="font-size: 13px; font-weight: 700; color: {border_color};">{risk_severity}</span>
                                            </div>
                                            {mitigation_html}
                                        </div>
                                        """
                                        render_clean_html(risk_html)
                                    st.markdown("<div style='margin-bottom: 25px;'></div>", unsafe_allow_html=True)
 
                            # Render risk groups
                            render_risk_group("HIGH RISKS", high_risks, "#EF4444", "rgba(239, 68, 68, 0.08)", "🔴")
                            render_risk_group("MEDIUM RISKS", med_risks, "#F59E0B", "rgba(245, 158, 11, 0.08)", "🟡")
                            render_risk_group("LOW RISKS", low_risks, "#10B981", "rgba(16, 185, 129, 0.08)", "🟢")
                            render_risk_group("GENERAL RISKS", gen_risks, "#94A3B8", "rgba(148, 163, 184, 0.08)", "⚪")
                            
                        if DEBUG_MODE:
                            errors = result.get("risk_errors", [])
                            if errors:
                                with st.expander("🔍 Risk Node Debug Info (Errors & Warnings)", expanded=False):
                                    for err in errors:
                                        st.write(f"- {err}")
                                        
                    # Recommendations Tab
                    with tab_recs:
                        rec_data = extract_advisor_recommendation_safe(result)
                        
                        if result.get("advisor_status") in ["parsing_failed", "exception"] or not rec_data or "could not be generated" in rec_data.get("final_verdict", "").lower():
                            st.info("Recommendations could not be generated.")
                        else:
                            status_label, badge_color, badge_bg = get_recommendation_status_safe(result)
                            steps_list = rec_data.get("suggested_next_steps", [])
                            steps_list_html = ""
                            if steps_list and isinstance(steps_list, list):
                                for stp in steps_list:
                                    stp_clean = clean_markdown_symbols(str(stp))
                                    steps_list_html += f"<li style='margin-bottom: 6px; color: #E2E8F0;'>{stp_clean}</li>"
                            else:
                                steps_list_html = "<li style='color: #E2E8F0;'>Next steps roadmap under review.</li>"
 
                            rec_html = f"""
                            <div style="background: rgba(17, 25, 40, 0.85); border: 2px solid #4F46E5; border-radius: 24px; padding: 35px; box-shadow: 0 0 40px rgba(79, 70, 229, 0.15); font-family: 'Inter', sans-serif;">
                                <div style="display: flex; justify-content: flex-start; margin-bottom: 25px;">
                                    <span style="font-family: 'Inter', sans-serif; font-size: 14px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; padding: 6px 16px; border-radius: 50px; background: {badge_bg}; color: {badge_color}; border: 1px solid rgba(255,255,255,0.06);">{status_label}</span>
                                </div>
                                <div style="margin-bottom: 25px; background: rgba(255, 255, 255, 0.02); border: 1px solid rgba(255, 255, 255, 0.04); border-radius: 16px; padding: 20px;">
                                    <h3 style="font-family: 'Inter', sans-serif; font-size: 15px; font-weight: 700; color: #FFFFFF; margin-bottom: 6px; text-transform: uppercase; letter-spacing: 0.05em; color: #7C3AED;">Why this score? (Score Rationale)</h3>
                                    <p style="font-family: 'Inter', sans-serif; font-size: 13.5px; color: #E2E8F0; line-height: 1.6; margin: 0;">{clean_markdown_symbols(rec_data.get('score_rationale', ''))}</p>
                                </div>
                                <div style="margin-bottom: 25px;">
                                    <h3 style="font-family: 'Inter', sans-serif; font-size: 16px; font-weight: 700; color: #FFFFFF; margin-bottom: 8px; text-transform: uppercase; letter-spacing: 0.05em;">Suggested Next Steps</h3>
                                    <hr style="border: 1px solid rgba(255,255,255,0.08); margin: 0 0 12px 0;">
                                    <ol style="margin: 0; padding-left: 20px; font-size: 14px; color: #94A3B8; line-height: 1.7;">{steps_list_html}</ol>
                                </div>
                                <div>
                                    <h3 style="font-family: 'Inter', sans-serif; font-size: 16px; font-weight: 700; color: #FFFFFF; margin-bottom: 8px; text-transform: uppercase; letter-spacing: 0.05em;">Final Verdict</h3>
                                    <hr style="border: 1px solid rgba(255,255,255,0.08); margin: 0 0 12px 0;">
                                    <p style="font-family: 'Inter', sans-serif; font-size: 14px; color: #E2E8F0; line-height: 1.7; margin-top: 8px; white-space: pre-wrap;">{rec_data.get('final_verdict', '')}</p>
                                </div>
                            </div>
                            """
                            render_clean_html(rec_html)
                            
                        if DEBUG_MODE:
                            errors = result.get("advisor_errors", [])
                            if errors:
                                with st.expander("🔍 Advisor Node Debug Info (Errors & Warnings)", expanded=False):
                                    for err in errors:
                                        st.write(f"- {err}")
                     
                else:
                    st.error(f"Error: {result.status_code} - {result.text}")
                     
            except requests.exceptions.ConnectionError:
                st.error("Error: Unable to connect to the SparkIQ API. Please ensure the server is running.")
            except Exception as e:
                st.error(f"An unexpected frontend processing error occurred: {str(e)}")
        else:
            st.error("Please enter your startup idea.")
 
if __name__ == "__main__":
    main()