import os
from dotenv import load_dotenv
from tools.web_search_tool import web_search
from config import REPO_ID, TEMPERATURE, MAX_NEW_TOKENS, LLM_PROVIDER, GROQ_MODEL

load_dotenv()

tools_list = [web_search]

groq_api_key = os.getenv("GROQ_API_KEY")
hf_token = os.getenv("HUGGINGFACEHUB_API_TOKEN")

provider = (LLM_PROVIDER or "").lower().strip()

# Prefer Groq if key is present or if explicitly requested
if provider == "groq" or (groq_api_key and provider != "huggingface"):
    if not groq_api_key:
        raise ValueError(
            "GROQ_API_KEY environment variable is not set. "
            "Please obtain a free API key at https://console.groq.com/keys and set GROQ_API_KEY in your .env file."
        )
    from langchain_groq import ChatGroq
    model_name = GROQ_MODEL or "llama-3.3-70b-versatile"
    chat_model = ChatGroq(
        model=model_name,
        temperature=TEMPERATURE,
        max_tokens=MAX_NEW_TOKENS,
        groq_api_key=groq_api_key,
    )
    deterministic_chat_model = ChatGroq(
        model=model_name,
        temperature=0.1,
        max_tokens=MAX_NEW_TOKENS,
        groq_api_key=groq_api_key,
    )
else:
    if not hf_token:
        raise ValueError(
            "No LLM credentials configured. Set GROQ_API_KEY (recommended) or HUGGINGFACEHUB_API_TOKEN in .env."
        )
    from langchain_huggingface import ChatHuggingFace, HuggingFaceEndpoint
    chat_model = ChatHuggingFace(
        llm=HuggingFaceEndpoint(
            repo_id=REPO_ID,
            max_new_tokens=MAX_NEW_TOKENS,
            temperature=TEMPERATURE,
            huggingfacehub_api_token=hf_token
        )
    )
    deterministic_chat_model = ChatHuggingFace(
        llm=HuggingFaceEndpoint(
            repo_id=REPO_ID,
            max_new_tokens=MAX_NEW_TOKENS,
            temperature=0.1,
            huggingfacehub_api_token=hf_token
        )
    )

llm_with_tools = chat_model.bind_tools(tools_list)