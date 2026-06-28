import os

# URL
BASE_URL = "https://sparkiq-exrj.onrender.com"
# chat model
REPO_ID = "openai/gpt-oss-120b"     #"deepseek-ai/DeepSeek-V3-0324"
TEMPERATURE = 0.7
MAX_NEW_TOKENS = 2048

DEBUG_MODE = False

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

# Debug mode flag (set True to expose raw errors in UI)
DEBUG_MODE = False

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