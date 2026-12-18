from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Annotated
from graphs.workflow import build_graph
import os
import json
from datetime import datetime

# Import the project logger
from logging_config import logger

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
graph = build_graph()

# Ensure reports directory exists
REPORTS_DIR = os.path.join(os.path.dirname(__file__), "reports")
os.makedirs(REPORTS_DIR, exist_ok=True)

# pydantic model for request body
class StartupIdea(BaseModel):
    startup_idea: Annotated[str, Field(..., description="Startup idea to validate")]

@app.get("/")
def read_root():
    return {"message": "Welcome to the SparkIQ API"}

@app.post("/validate")
async def research(idea: StartupIdea):
    try:
        logger.info(f"Received validation request for idea: {idea.startup_idea}")
        result = await graph.ainvoke(
            {
                "startup_idea": idea.startup_idea,
                "market_analysis": None,
                "market_status": "missing",
                "market_errors": [],
                "market_duration": 0.0,
                
                "competition_analysis": None,
                "competition_status": "missing",
                "competition_errors": [],
                "competition_duration": 0.0,
                
                "risk_assessment": None,
                "risk_status": "missing",
                "risk_errors": [],
                "risk_duration": 0.0,
                
                "advisor_recommendations": None,
                "advisor_status": "missing",
                "advisor_errors": [],
                "advisor_duration": 0.0,
                
                "advice": None,
                "messages": [],
            }
        )

        # Print debug summaries on server logs
        print("=" * 60)
        print(f"SparkIQ Run Summary for: {idea.startup_idea[:50]}...")
        print(f"Market Status:        {result.get('market_status')} ({result.get('market_duration')}s)")
        print(f"Competition Status:   {result.get('competition_status')} ({result.get('competition_duration')}s)")
        print(f"Risk Status:          {result.get('risk_status')} ({result.get('risk_duration')}s)")
        print(f"Advisor Status:       {result.get('advisor_status')} ({result.get('advisor_duration')}s)")
        print("=" * 60)

        # Save report as JSON and Markdown
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        json_path = os.path.join(REPORTS_DIR, f"report_{timestamp}.json")
        md_path = os.path.join(REPORTS_DIR, f"report_{timestamp}.md")
        
        # Strip messages object because BaseMessage is not directly JSON-serializable
        serializable_result = {k: v for k, v in result.items() if k != "messages"}
        
        with open(json_path, "w", encoding="utf-8") as jf:
            json.dump(serializable_result, jf, ensure_ascii=False, indent=2)
            
        with open(md_path, "w", encoding="utf-8") as mf:
            mf.write("# SparkIQ Validation Report\n\n")
            for key, value in serializable_result.items():
                mf.write(f"## {key}\n{value}\n\n")
                
        logger.info(f"Validation completed and report saved to {json_path} and {md_path}")
        return JSONResponse(status_code=200, content=serializable_result)
    except Exception as e:
        logger.error(f"Error during validation: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))