/**
 * Safely strip markdown formatting marks for plain-text headings/cards.
 */
export function cleanMarkdownSymbols(text) {
  if (!text) return "";
  return String(text)
    .replace(/\*\*/g, "")
    .replace(/__/g, "")
    .replace(/##/g, "")
    .replace(/---/g, "")
    .replace(/\*/g, "")
    .trim();
}

/**
 * Safely parse a JSON string (optionally wrapped in ```json fences).
 */
export function safeParseJson(raw) {
  if (!raw) return null;
  if (typeof raw === "object") return raw;

  let text = String(raw).trim();
  if (text.startsWith("```")) {
    text = text.replace(/^```(?:json)?\s*/i, "").replace(/\s*```$/, "").trim();
  }

  try {
    return JSON.parse(text);
  } catch {
    const start = text.indexOf("{");
    const end = text.lastIndexOf("}");
    if (start !== -1 && end > start) {
      try {
        return JSON.parse(text.slice(start, end + 1));
      } catch {
        return null;
      }
    }
    return null;
  }
}

export function extractSummarySection(result) {
  const fallback = { detailedSummary: [], keyOpportunities: [] };
  if (!result) return fallback;

  const adviceObj = safeParseJson(result.advice);
  const recObj = safeParseJson(result.advisor_recommendations);

  const summary =
    adviceObj?.summary ||
    adviceObj ||
    recObj?.summary ||
    null;

  if (!summary || typeof summary !== "object") {
    return fallback;
  }

  let detailed = summary.detailed_summary || [];
  if (typeof detailed === "string") {
    detailed = detailed
      .split("\n")
      .map((line) => line.trim().replace(/^[-*•]\s*/, ""))
      .filter((line) => line.length > 10);
  }

  return {
    detailedSummary: Array.isArray(detailed) ? detailed : [],
    keyOpportunities: Array.isArray(summary.key_opportunities)
      ? summary.key_opportunities
      : [],
  };
}

export function extractCompetitors(result) {
  const raw = safeParseJson(result?.competition_analysis);
  if (!raw) {
    return { competitors: [], keyDifferentiators: [], strategicPositioning: "" };
  }

  const data = raw.competition_analysis
    ? safeParseJson(raw.competition_analysis) || raw
    : raw;

  const list = Array.isArray(data)
    ? data
    : Array.isArray(data?.competitors)
      ? data.competitors
      : [];

  const competitors = list.map((item) => ({
    name: item?.name || item?.competitor || "Key Competitor",
    description:
      item?.description ||
      item?.offering ||
      item?.features ||
      "Detailed competitor analysis description not available.",
    pricing: item?.pricing || "Not Available",
    strengths: Array.isArray(item?.strengths) ? item.strengths : [],
    weaknesses: Array.isArray(item?.weaknesses) ? item.weaknesses : [],
  }));

  return {
    competitors,
    keyDifferentiators: Array.isArray(data?.key_differentiators)
      ? data.key_differentiators
      : [],
    strategicPositioning: data?.strategic_positioning || "",
  };
}

export function normalizeSeverity(sev) {
  const s = String(sev || "").toLowerCase();
  if (s.includes("high")) return "High Risk";
  if (s.includes("medium")) return "Medium Risk";
  if (s.includes("low")) return "Low Risk";
  return "General Risk";
}

export function extractRisks(result) {
  const raw = safeParseJson(result?.risk_assessment);
  if (!raw) return [];

  if (Array.isArray(raw.categories)) {
    const items = [];
    for (const cat of raw.categories) {
      const category = cat?.category || "General Risks";
      for (const r of cat?.risks || []) {
        items.push({
          category,
          title: r?.title || "Risk Factor",
          description: r?.description || r?.explanation || "",
          severity: normalizeSeverity(r?.severity),
          mitigation: r?.mitigation || "",
        });
      }
    }
    return items;
  }

  const flat = Array.isArray(raw) ? raw : Array.isArray(raw.risks) ? raw.risks : [];
  return flat.map((r) => ({
    category: r?.category || "General Risks",
    title: r?.title || r?.name || "Risk Factor",
    description: r?.description || r?.explanation || "",
    severity: normalizeSeverity(r?.severity),
    mitigation: r?.mitigation || "",
  }));
}

export function extractRecommendations(result) {
  const raw = safeParseJson(result?.advisor_recommendations);
  const rec = raw?.recommendations || raw;

  if (!rec || typeof rec !== "object") {
    return null;
  }

  const score = Number.isFinite(Number(rec.startup_score))
    ? Number(rec.startup_score)
    : 70;

  return {
    startupScore: score,
    scoreRationale: rec.score_rationale || "",
    suggestedNextSteps: Array.isArray(rec.suggested_next_steps)
      ? rec.suggested_next_steps
      : [],
    finalVerdict: rec.final_verdict || "",
  };
}

export function getRecommendationBadge(score) {
  if (score >= 90) {
    return {
      label: `Strong Go (Score: ${score}/100)`,
      dot: "🟢",
      color: "#10B981",
      bg: "rgba(16, 185, 129, 0.12)",
    };
  }
  if (score >= 75) {
    return {
      label: `Approved (Score: ${score}/100)`,
      dot: "🟢",
      color: "#10B981",
      bg: "rgba(16, 185, 129, 0.12)",
    };
  }
  if (score >= 60) {
    return {
      label: `Conditional Go (Score: ${score}/100)`,
      dot: "🟡",
      color: "#F59E0B",
      bg: "rgba(245, 158, 11, 0.12)",
    };
  }
  if (score >= 40) {
    return {
      label: `High Risk (Score: ${score}/100)`,
      dot: "🟠",
      color: "#F97316",
      bg: "rgba(249, 115, 22, 0.12)",
    };
  }
  return {
    label: `Reject (Score: ${score}/100)`,
    dot: "🔴",
    color: "#EF4444",
    bg: "rgba(239, 68, 68, 0.12)",
  };
}
