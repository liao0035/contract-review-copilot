import type { Page, RiskFinding, Severity } from "../types/contract";

export interface Segment {
  start: number;
  text: string;
  // Empty for plain text. Highest severity first.
  risks: RiskFinding[];
}

const SEVERITY_RANK: Record<Severity, number> = { HIGH: 0, MEDIUM: 1, LOW: 2 };

/** Splits a page at every quote boundary, so overlapping quotes both show. */
export function buildSegments(page: Page, risks: RiskFinding[]): Segment[] {
  const ranges = risks.flatMap((risk) => {
    if (risk.page_number !== page.page_number || !risk.exact_quote) return [];
    const start = page.text.indexOf(risk.exact_quote);
    if (start < 0) return [];
    return [{ start, end: start + risk.exact_quote.length, risk }];
  });

  const boundaries = [
    ...new Set([
      0,
      page.text.length,
      ...ranges.flatMap((r) => [r.start, r.end]),
    ]),
  ].sort((a, b) => a - b);

  return boundaries.slice(0, -1).map((start, index) => {
    const end = boundaries[index + 1]!;
    return {
      start,
      text: page.text.slice(start, end),
      risks: ranges
        .filter((r) => r.start <= start && r.end >= end)
        .map((r) => r.risk)
        .sort((a, b) => SEVERITY_RANK[a.severity] - SEVERITY_RANK[b.severity]),
    };
  });
}
