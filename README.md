# 🚀 SpartIQ — AI-Powered Startup Idea Validation Platform

[![Python Version](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688.svg?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.46%2B-FF4B4B.svg?style=flat&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.5%2B-FFA500.svg)](https://langchain-ai.github.io/langgraph/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**SpartIQ** is an enterprise-grade, AI-driven validation engine designed to evaluate startup ideas through multi-dimensional research, real-time web intelligence, and automated decision-making. 

Powered by **LangGraph** orchestration, **FastAPI** microservices, and **Streamlit** client-side rendering, SpartIQ simulates an investment committee by executing concurrent market analysis, competitor intelligence gathering, and risk assessments to produce high-fidelity investment readiness reports.

---

## 🗺️ Architectural Workflow

SpartIQ coordinates multiple AI agents using a directed workflow managed by **LangGraph**. The workflow utilizes parallel execution via thread pools to minimize latency, falling back dynamically on rate limits or API hiccups to ensure robust operation.

```mermaid
graph TD
    %% Styling
    classDef client fill:#e1f5fe,stroke:#01579b,stroke-width:2px;
    classDef server fill:#efebe9,stroke:#4e342e,stroke-width:2px;
    classDef agent fill:#efe8ff,stroke:#512da8,stroke-width:2px;
    classDef ext fill:#e8f5e9,stroke:#1b5e20,stroke-width:2px;
    classDef storage fill:#fff3e0,stroke:#e65100,stroke-width:2px;

    User([Entrepreneur / Investor]) -->|Input Startup Idea| UI[Streamlit Client]:::client
    UI -->|POST /validate| API[FastAPI Server]:::server
    API -->|ainvoke| Graph[LangGraph Orchestrator]:::server
    
    subgraph Parallel Analyses [Concurrent Execution: ThreadPoolExecutor]
        MA[Market Analyst Agent]:::agent
        CA[Competitor Analyst Agent]:::agent
        RA[Risk Assessor Agent]:::agent
    end
    
    Graph --> Parallel_Start{Start Parallel}
    Parallel_Start --> MA
    Parallel_Start --> CA
    Parallel_Start --> RA
    
    MA -->|DuckDuckGo API| DDG_M[(Web Search)]:::ext
    CA -->|DuckDuckGo API| DDG_C[(Web Search)]:::ext
    
    MA -->|Market Report| Parallel_End{Gather Results}
    CA -->|Competitor Landscape| Parallel_End
    RA -->|Risk Matrices| Parallel_End
    
    Parallel_End -->|State Aggregate| ADV[Strategic Advisor Agent]:::agent
    ADV -->|Decision Metrics + Advice| Graph_End([Workflow Complete])
    
    Graph_End -->|Generate Reports| Files[(JSON / MD Reports)]:::storage
    Graph_End -->|Return Payload| API
    API -->|Interactive Dashboard| UI
```

---

## ✨ Key Features

*   **⚡ Concurrent Agent Orchestration**: Parallel execution of analysis nodes (Market, Competitors, and Risks) utilizing Python's `concurrent.futures.ThreadPoolExecutor` within a structured LangGraph topology.
*   **🌐 Real-Time Search Grounding**: Integrated web-search tool with DuckDuckGo APIs to fetch live market indicators, competitors, and trends. Includes rate-limiting mitigation via randomized delay curves.
*   **📊 Quantified Scoring Engine**: Custom scoring algorithms mapping Qualitative Agent outputs into Quantitative Metrics across market viability, competitive entry barriers, technical risk, and scalability.
*   **🛡️ Resilient Failover Strategies**: Intelligent error handling that catches API timeout exceptions or HuggingFace endpoints overloads, returning meaningful degradation states instead of outright workflow crashes.
*   **📄 Automated Artifact Generation**: Creates both machine-readable JSON payloads and executive Markdown summaries of validation runs inside the `/reports` directory.
*   **🎨 Premium Glassmorphism UI**: Beautiful, interactive Streamlit frontend with clean typography, custom metrics cards, styled HTML alerts, and agent telemetry tracking.

---

## 📂 Project Directory Structure

```text
SpartIQ/
├── main.py                     # FastAPI REST API (Endpoints, Serialization, File Export)
├── app.py                      # Streamlit GUI Application (Aesthetics, Parsing, Markdown Cleaning)
├── config.py                   # Platform constants, model hyperparameters, scoring thresholds
├── logging_config.py           # Structured logging configurations & log-rotation endpoints
├── pyproject.toml              # Modern Python packaging configuration (compatible with uv)
├── requirements.txt            # Package dependencies manifest
├── uv.lock                     # Locked dependency tree for deterministic builds
├── graphs/
│   └── workflow.py            # LangGraph StateGraph schema & parallel thread orchestration
├── nodes/                      # Logic layers for specialized AI Agent nodes
│   ├── market_analyst.py       # Customer segments, market sizing, and industry trends
│   ├── competitor_analysis.py  # Competitor discovery, positioning analysis
│   ├── risk_assessor.py        # Operational, regulatory, tech, and financial risk evaluation
│   └── advisor.py              # Quantitative score weighting & strategic recommendations
├── state/
│   └── agent_state.py          # Unified TypedDict definitions mapping Graph Shared State
├── models/
│   └── chat_model.py           # Hugging Face endpoint connection & LLM bindings
├── tools/
│   └── web_search_tool.py      # DuckDuckGo search integration with anti-rate-limit logic
└── prompts/                    # Externalized system prompt templates for prompt isolation
    ├── market_analyst.txt
    ├── competitor_analyst_prompt.txt
    ├── risk_assessor.txt
    └── advisor.txt
```

---

## ⚙️ Configuration & Scoring Metrics

The system's behavior can be fine-tuned via [`config.py`](file:///c:/Users/sonik/OneDrive/StartUp%20AI/StartUp%20AI/SpartIQ/config.py). 

### Model Hyperparameters
```python
REPO_ID = "openai/gpt-oss-120b"   # Base LLM deployed on Hugging Face Endpoints
TEMPERATURE = 0.7                 # Agent creativity parameter
MAX_NEW_TOKENS = 2048             # Maximum response context length
```

### Strategic Recommendation Thresholds
SpartIQ aggregates score segments into an overall Startup Score ($0\text{--}100$). Decisions are mapped to dynamic recommendation buckets:

| Threshold | Recommendation | Rationale / Actions |
| :--- | :--- | :--- |
| **$\ge 90$** | `STRONG GO` | Excellent indicators across all quadrants. Highly viable, low relative barriers. |
| **$75\text{--}89$** | `APPROVED` | Strong viability, minor addressable risk elements. Proceed to prototyping. |
| **$60\text{--}74$** | `CONDITIONAL GO` | Moderate viability. Must mitigate specific risk factors identified in report. |
| **$< 40$** | `HIGH RISK` | Significant structural defects, high competition, or market size constraints. Pivot advised. |

---

## 🚀 Getting Started

### Prerequisites
*   **Python 3.11+**
*   **Hugging Face Access Token** with access to your configured repository model.

---

### Installation

#### Option A: Using `uv` (Recommended - Ultra Fast)
The repository contains a `uv.lock` file. If you have [`uv`](https://github.com/astral-sh/uv) installed, setup is instant:

```bash
# Sync environment and install dependencies
uv sync

# Activate the virtual environment
# On Windows (PowerShell):
.venv\Scripts\Activate.ps1
# On Linux/macOS:
source .venv/bin/activate
```

#### Option B: Using standard `venv` and `pip`
```bash
# Create virtual environment
python -m venv .venv

# Activate the virtual environment
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Linux/macOS:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

---

### Environment Setup
Create a `.env` file in the root directory:
```env
HUGGINGFACEHUB_API_TOKEN=your_huggingface_api_token_here
```

---

### Running the Platform

SpartIQ operates as a decoupled frontend-backend application.

#### 1. Start the FastAPI Backend
In your activated terminal, start the API server:
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```
*   **Interactive Docs (Swagger UI)**: [http://localhost:8000/docs](http://localhost:8000/docs)
*   **Health Check**: [http://localhost:8000/](http://localhost:8000/)

#### 2. Start the Streamlit Frontend
In a secondary terminal (with environment activated), launch the client app:
```bash
streamlit run app.py
```
*   **Client Interface**: [http://localhost:8501](http://localhost:8501)

---

## 🔌 API Documentation

### Validate Startup Idea
*   **Endpoint**: `POST /validate`
*   **Payload Format**: `application/json`

**Request Body:**
```json
{
  "startup_idea": "A decentralized peer-to-peer electricity trading platform for residential solar owners."
}
```

**Response Block (Sample):**
```json
{
  "startup_idea": "Original idea",
  "market_analysis": "Market insights and opportunities",
  "competition_analysis": "Competitive landscape assessment", 
  "risk_assessment": "Risk factors and mitigation strategies",
  "advisor_recommendations": "Go/No-Go/Conditional Go",
  "advice": "Strategic recommendations and next steps"
}
```

## Limitations & Considerations

- **API Dependencies**: Relies on Hugging Face and DuckDuckGo services
- **Rate Limits**: Free tier API usage may have limitations
- **Search Quality**: Analysis quality depends on available web content
- **Response Time**: Initial model loading may cause delays
- **Data Privacy**: Ensure sensitive business ideas are handled appropriately

## Troubleshooting

### Common Issues

**"Unable to connect to the VettIQ API"**
- Ensure FastAPI backend is running on port 8000
- Check firewall settings and port availability
- Verify BASE_URL configuration in config.py

**"Authentication Error" with Hugging Face**
- Verify HUGGINGFACEHUB_API_TOKEN in .env file
- Ensure token has appropriate model access permissions
- Check token validity on Hugging Face platform

**Slow Response Times**
- Free tier models may have longer loading times
- Consider upgrading to paid Hugging Face plan
- Monitor network connectivity for web search operations

**No Search Results**
- Verify internet connectivity
- Try alternative keyword variations
- Check DuckDuckGo service availability

### Debug Mode
Monitor console output from both FastAPI and Streamlit terminals for detailed error logging and agent decision tracking.

## Contributing

We welcome contributions! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- **[LangGraph](https://langchain-ai.github.io/langgraph/)** for workflow orchestration
- **[Hugging Face](https://huggingface.co/)** for language model infrastructure
- **[FastAPI](https://fastapi.tiangolo.com/)** for high-performance API framework
- **[Streamlit](https://streamlit.io/)** for rapid frontend development
- **[DuckDuckGo](https://duckduckgo.com/)** for privacy-focused search functionality

## Future Enhancements

- [ ] **Multi-Company Analysis**: Batch validation of multiple startup ideas
- [ ] **Sentiment Analysis**: Market sentiment tracking and analysis
- [ ] **Financial Modeling**: Revenue projections and funding recommendations
- [ ] **Industry Templates**: Specialized validation frameworks by sector
- [ ] **Export Functionality**: PDF/Word report generation
- [ ] **Collaboration Features**: Team-based validation workflows
- [ ] **Historical Tracking**: Progress monitoring and idea evolution
- [ ] **Integration APIs**: Connect with business planning tools
- [ ] **Advanced Visualizations**: Interactive charts and market maps
- [ ] **Localization**: Multi-language support for global markets

---

**Ready to validate your next big idea?** 

For support, feature requests, or contributions, please visit our [GitHub Issues](../../issues) page.