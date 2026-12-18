import { useState } from "react";
import SummaryTab from "./components/SummaryTab";
import MarketTab from "./components/MarketTab";
import CompetitionTab from "./components/CompetitionTab";
import RisksTab from "./components/RisksTab";
import RecommendationsTab from "./components/RecommendationsTab";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api";

const TABS = [
  { id: "summary", label: "📋 Summary" },
  { id: "market", label: "📊 Market Analysis" },
  { id: "competition", label: "⚔️ Competition" },
  { id: "risks", label: "🛡️ Risks" },
  { id: "recommendations", label: "💡 Recommendations" },
];

export default function App() {
  const [idea, setIdea] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [activeTab, setActiveTab] = useState("summary");

  async function handleAnalyze(e) {
    e.preventDefault();
    const trimmed = idea.trim();
    if (!trimmed) {
      setError("Please enter your startup idea.");
      return;
    }

    setError("");
    setLoading(true);
    setResult(null);

    try {
      const response = await fetch(`${API_BASE}/validate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ startup_idea: trimmed }),
      });

      if (!response.ok) {
        const text = await response.text();
        throw new Error(`Error: ${response.status} - ${text}`);
      }

      const data = await response.json();
      setResult(data);
      setActiveTab("summary");
    } catch (err) {
      if (err instanceof TypeError) {
        setError(
          "Unable to connect to the SparkIQ API. Please ensure the FastAPI server is running on port 8000."
        );
      } else {
        setError(err.message || "An unexpected error occurred.");
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app-container">
      <header className="hero">
        <div className="hero-brand">🚀 SparkIQ</div>
        <h1 className="hero-title">AI-Powered Startup Validation Platform</h1>
        <p className="hero-subtitle">
          Validate startup ideas using AI-powered market intelligence, competitor
          research, risk analysis, and strategic recommendations.
        </p>
      </header>

      <form onSubmit={handleAnalyze}>
        <div className="input-card">
          <label className="input-label" htmlFor="startup-idea-input">
            Describe your startup idea...
          </label>
          <textarea
            id="startup-idea-input"
            className="idea-textarea"
            value={idea}
            onChange={(e) => setIdea(e.target.value)}
            placeholder="Example: AI-powered warehouse rental platform connecting businesses with unused storage spaces."
          />
        </div>

        <button className="analyze-btn" type="submit" disabled={loading}>
          {loading ? "Analyzing Startup..." : "🚀 Analyze Startup"}
        </button>
      </form>

      {error && <div className="alert alert-error">{error}</div>}

      {loading && (
        <div className="loading-card">
          <div className="loading-title">
            🤖 SparkIQ AI Agents Analyzing Startup Idea...
          </div>
          <div className="loading-bar-track">
            <div className="loading-bar-fill" />
          </div>
          <p className="loading-desc">
            Our AI validation pipeline is running sequential market analysis,
            competitor intelligence, risk evaluation, and strategic advisory
            scoring. Please wait a moment.
          </p>
        </div>
      )}

      {result && (
        <div>
          <div className="alert alert-success">Analysis Complete!</div>

          <div className="tabs-bar" role="tablist">
            {TABS.map((tab) => (
              <button
                key={tab.id}
                type="button"
                role="tab"
                aria-selected={activeTab === tab.id}
                className={`tab-btn ${activeTab === tab.id ? "active" : ""}`}
                onClick={() => setActiveTab(tab.id)}
              >
                {tab.label}
              </button>
            ))}
          </div>

          <div className="tab-panel">
            {activeTab === "summary" && <SummaryTab result={result} />}
            {activeTab === "market" && <MarketTab result={result} />}
            {activeTab === "competition" && <CompetitionTab result={result} />}
            {activeTab === "risks" && <RisksTab result={result} />}
            {activeTab === "recommendations" && (
              <RecommendationsTab result={result} />
            )}
          </div>
        </div>
      )}
    </div>
  );
}
