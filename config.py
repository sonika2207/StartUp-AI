import os
from dotenv import load_dotenv

load_dotenv()

# URL
BASE_URL = os.getenv("BASE_URL", "http://localhost:8000")

# LLM Provider: "groq" (recommended, free) or "huggingface"
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq" if os.getenv("GROQ_API_KEY") else "huggingface")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

# Hugging Face chat model fallback
REPO_ID = os.getenv("REPO_ID", "openai/gpt-oss-120b")
TEMPERATURE = float(os.getenv("TEMPERATURE", 0.7))
MAX_NEW_TOKENS = int(os.getenv("MAX_NEW_TOKENS", 3072))

# Debug mode flag (set True to expose raw errors in UI)
DEBUG_MODE = os.getenv("DEBUG_MODE", "True").lower() in ("true", "1", "t")

# Prompts paths
ADVISOR_PROMPT_PATH = os.path.join("prompts","advisor.txt")
MARKET_ANALYST_PROMPT_PATH = os.path.join("prompts","market_analyst.txt")
COMPETITOR_ANALYSIS_PROMPT_PATH = os.path.join("prompts","competitor_analyst_prompt.txt")
RISK_ASSESSOR_PROMPT_PATH = os.path.join("prompts","risk_assessor.txt")

# Graph
REPORTS_PATH = "reports"
GRAPH_VISUALIZATION_PATH = os.path.join(REPORTS_PATH,"vettIQ_graph.png")

# Analysis ordering
ANALYSIS_LIST=["market_analysis","competition_analysis","risk_assessment"]



# Scoring thresholds (0-100 scale)
MARKET_HIGH_THRESH = 80
MARKET_MOD_THRESH = 60
COMPETITION_LOW_THRESH = 80  # >=80 => Low competition
COMPETITION_MOD_THRESH = 60   # 60-79 => Moderate competition
RISK_HIGH_THRESH = 70
RISK_MOD_THRESH = 40
SCALABILITY_HIGH_THRESH = 80
SCALABILITY_MOD_THRESH = 60

# Recommendation bucket thresholds (startup_score)
RECOMMEND_STRONG_GO = 90
RECOMMEND_APPROVED = 75
RECOMMEND_CONDITIONAL_GO = 60
RECOMMEND_HIGH_RISK = 40