import DebugBox from "./DebugBox";
import { cleanMarkdownSymbols, extractSummarySection } from "../utils/parsers";

export default function SummaryTab({ result }) {
  const { detailedSummary, keyOpportunities } = extractSummarySection(result);
  const failed =
    ["parsing_failed", "exception"].includes(result?.advisor_status) &&
    detailedSummary.length === 0;

  return (
    <div>
      <h3 className="section-heading">📋 Executive Summary</h3>

      {failed ? (
        <div className="alert alert-info">
          Market analysis could not be generated. Recommendations could not be generated.
        </div>
      ) : (
        <div className="glass-subcard">
          <div>
            <h4 className="subcard-label">Detailed Summary</h4>
            <ul className="styled-list">
              {detailedSummary.length > 0 ? (
                detailedSummary.map((point, idx) => {
                  const str = String(point).trim();
                  const colonIdx = str.indexOf(":");
                  if (colonIdx > 0) {
                    const label = cleanMarkdownSymbols(str.slice(0, colonIdx));
                    const body = cleanMarkdownSymbols(str.slice(colonIdx + 1));
                    return (
                      <li key={idx}>
                        <strong style={{ color: "#FFFFFF" }}>{label}:</strong> {body}
                      </li>
                    );
                  }
                  return <li key={idx}>{cleanMarkdownSymbols(str)}</li>;
                })
              ) : (
                <li>Detailed summary under review.</li>
              )}
            </ul>
          </div>

          <div className="divider-top">
            <h4 className="subcard-label">Key Opportunities</h4>
            <ul className="styled-list" style={{ color: "var(--text-muted)" }}>
              {keyOpportunities.length > 0 ? (
                keyOpportunities.map((op, idx) => (
                  <li key={idx}>{cleanMarkdownSymbols(op)}</li>
                ))
              ) : (
                <li>Opportunities details under review.</li>
              )}
            </ul>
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
