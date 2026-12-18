import DebugBox from "./DebugBox";
import {
  cleanMarkdownSymbols,
  extractRecommendations,
  getRecommendationBadge,
} from "../utils/parsers";

export default function RecommendationsTab({ result }) {
  const rec = extractRecommendations(result);
  const failed =
    ["parsing_failed", "exception"].includes(result?.advisor_status) ||
    !rec ||
    rec.finalVerdict.toLowerCase().includes("could not be generated");

  const badge = rec ? getRecommendationBadge(rec.startupScore) : null;

  return (
    <div>
      {failed ? (
        <div className="alert alert-info">
          Recommendations could not be generated.
        </div>
      ) : (
        <div className="recs-card">
          <span
            className="score-pill"
            style={{ background: badge.bg, color: badge.color }}
          >
            {badge.dot} {badge.label}
          </span>

          <div className="rationale-box">
            <h4 className="subcard-label">Why this score? (Score Rationale)</h4>
            <p className="field-text" style={{ marginBottom: 0 }}>
              {cleanMarkdownSymbols(rec.scoreRationale)}
            </p>
          </div>

          <div style={{ marginBottom: "1.4rem" }}>
            <h4 className="recs-section-title">Suggested Next Steps</h4>
            <hr className="risk-group-divider" />
            <ol className="styled-list" style={{ color: "var(--text-muted)" }}>
              {rec.suggestedNextSteps.length > 0 ? (
                rec.suggestedNextSteps.map((step, idx) => (
                  <li key={idx} style={{ color: "var(--text-secondary)" }}>
                    {cleanMarkdownSymbols(step)}
                  </li>
                ))
              ) : (
                <li>Next steps roadmap under review.</li>
              )}
            </ol>
          </div>

          <div>
            <h4 className="recs-section-title">Final Verdict</h4>
            <hr className="risk-group-divider" />
            <p className="verdict-text">{rec.finalVerdict}</p>
          </div>
        </div>
      )}

      <DebugBox
        status={result?.advisor_status}
        errors={result?.advisor_errors}
        title="🔍 Advisor Node Debug Info (Errors & Warnings)"
      />
    </div>
  );
}
