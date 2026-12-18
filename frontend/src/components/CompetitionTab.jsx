import DebugBox from "./DebugBox";
import { cleanMarkdownSymbols, extractCompetitors } from "../utils/parsers";

export default function CompetitionTab({ result }) {
  const { competitors, keyDifferentiators, strategicPositioning } =
    extractCompetitors(result);

  const failed =
    ["parsing_failed", "exception"].includes(result?.competition_status) ||
    competitors.length === 0;

  return (
    <div>
      <h3 className="section-heading">⚔️ Competitor Analysis</h3>

      {failed ? (
        <div className="alert alert-info">
          Competition analysis could not be generated.
        </div>
      ) : (
        <>
          <div className="comp-grid">
            {competitors.map((comp, idx) => (
              <div key={idx} className="comp-card">
                <div>
                  <h4 className="comp-name">🏢 {cleanMarkdownSymbols(comp.name)}</h4>
                  <p className="comp-desc">{cleanMarkdownSymbols(comp.description)}</p>

                  {comp.strengths.length > 0 && (
                    <div className="comp-sublist">
                      <strong>✨ Strengths:</strong>
                      <ul>
                        {comp.strengths.map((s, i) => (
                          <li key={i}>{cleanMarkdownSymbols(s)}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {comp.weaknesses.length > 0 && (
                    <div className="comp-sublist">
                      <strong>⚠️ Weaknesses:</strong>
                      <ul>
                        {comp.weaknesses.map((w, i) => (
                          <li key={i}>{cleanMarkdownSymbols(w)}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>

                <div className="comp-pricing">
                  {cleanMarkdownSymbols(comp.pricing)}
                </div>
              </div>
            ))}
          </div>

          {(keyDifferentiators.length > 0 || strategicPositioning) && (
            <div className="glass-subcard">
              {keyDifferentiators.length > 0 && (
                <div>
                  <h4 className="subcard-label">Key Differentiators</h4>
                  <ul className="styled-list">
                    {keyDifferentiators.map((d, idx) => (
                      <li key={idx}>{cleanMarkdownSymbols(d)}</li>
                    ))}
                  </ul>
                </div>
              )}

              {strategicPositioning && (
                <div className={keyDifferentiators.length > 0 ? "divider-top" : ""}>
                  <h4 className="subcard-label">Strategic Positioning</h4>
                  <p className="verdict-text">
                    {cleanMarkdownSymbols(strategicPositioning)}
                  </p>
                </div>
              )}
            </div>
          )}
        </>
      )}

      <DebugBox
        status={result?.competition_status}
        errors={result?.competition_errors}
        title="🔍 Competition Node Debug Info (Errors & Warnings)"
      />
    </div>
  );
}
