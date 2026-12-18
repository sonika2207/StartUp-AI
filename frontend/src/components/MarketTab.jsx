import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import DebugBox from "./DebugBox";

export default function MarketTab({ result }) {
  const analysis = result?.market_analysis || "";
  const failed =
    ["parsing_failed", "exception"].includes(result?.market_status) ||
    !analysis ||
    analysis.toLowerCase().includes("could not be generated");

  return (
    <div>
      <h3 className="section-heading">📊 Market Analysis</h3>

      {failed ? (
        <div className="alert alert-info">Market analysis could not be generated.</div>
      ) : (
        <div className="markdown-body">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>{analysis}</ReactMarkdown>
        </div>
      )}

      <DebugBox
        status={result?.market_status}
        errors={result?.market_errors}
        title="🔍 Market Node Debug Info (Errors & Warnings)"
      />
    </div>
  );
}
