import DebugBox from "./DebugBox";
import { cleanMarkdownSymbols, extractRisks } from "../utils/parsers";

const RISK_GROUPS = [
  {
    key: "High Risk",
    title: "HIGH RISKS",
    badge: "🔴",
    borderColor: "#EF4444",
    bgColor: "rgba(239, 68, 68, 0.08)",
  },
  {
    key: "Medium Risk",
    title: "MEDIUM RISKS",
    badge: "🟡",
    borderColor: "#F59E0B",
    bgColor: "rgba(245, 158, 11, 0.08)",
  },
  {
    key: "Low Risk",
    title: "LOW RISKS",
    badge: "🟢",
    borderColor: "#10B981",
    bgColor: "rgba(16, 185, 129, 0.08)",
  },
  {
    key: "General Risk",
    title: "GENERAL RISKS",
    badge: "⚪",
    borderColor: "#94A3B8",
    bgColor: "rgba(148, 163, 184, 0.08)",
  },
];

export default function RisksTab({ result }) {
  const risks = extractRisks(result);
  const failed =
    ["parsing_failed", "exception"].includes(result?.risk_status) ||
    risks.length === 0;

  return (
    <div>
      <h3 className="section-heading">🛡️ Risk Assessment</h3>

      {failed ? (
        <div className="alert alert-info">Risk assessment could not be generated.</div>
      ) : (
        RISK_GROUPS.map((group) => {
          const items = risks.filter((r) => r.severity === group.key);
          if (items.length === 0) return null;

          return (
            <div key={group.key}>
              <h4 className="risk-group-title">
                {group.badge} {group.title}
              </h4>
              <hr className="risk-group-divider" />

              {items.map((r, idx) => (
                <div
                  key={idx}
                  className="risk-card"
                  style={{
                    borderLeft: `5px solid ${group.borderColor}`,
                    background: group.bgColor,
                  }}
                >
                  <div className="risk-card-header">
                    <span className="risk-title">
                      ⚠️ {cleanMarkdownSymbols(r.title)}
                    </span>
                    <span className="risk-category-pill">{r.category}</span>
                  </div>

                  <div>
                    <span className="field-label">Description</span>
                    <p className="field-text">
                      {cleanMarkdownSymbols(r.description)}
                    </p>
                  </div>

                  <div style={{ marginBottom: r.mitigation ? "0.75rem" : 0 }}>
                    <span className="field-label">Severity</span>
                    <span
                      style={{
                        fontSize: "0.85rem",
                        fontWeight: 700,
                        color: group.borderColor,
                      }}
                    >
                      {r.severity}
                    </span>
                  </div>

                  {r.mitigation && (
                    <div className="divider-top" style={{ paddingTop: "0.75rem", marginTop: "0.5rem" }}>
                      <span className="field-label">Mitigation Strategy</span>
                      <p className="field-text" style={{ marginBottom: 0 }}>
                        {cleanMarkdownSymbols(r.mitigation)}
                      </p>
                    </div>
                  )}
                </div>
              ))}
            </div>
          );
        })
      )}

      <DebugBox
        status={result?.risk_status}
        errors={result?.risk_errors}
        title="🔍 Risk Node Debug Info (Errors & Warnings)"
      />
    </div>
  );
}
