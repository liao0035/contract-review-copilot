import { describe, expect, it } from "vitest";
import { review } from "../test/fixtures";
import type { RiskFinding } from "../types/contract";
import { buildSegments } from "./highlight";

const page = { page_number: 1, text: "alpha bravo charlie delta" };

const risk = (
  riskId: string,
  quote: string,
  overrides: Partial<RiskFinding> = {},
): RiskFinding => ({
  ...review.risks[0]!,
  risk_id: riskId,
  exact_quote: quote,
  ...overrides,
});

const summarize = (risks: RiskFinding[]) =>
  buildSegments(page, risks).map((segment) => [
    segment.text,
    segment.risks.map((r) => r.risk_id),
  ]);

describe("buildSegments", () => {
  it("splits the text around a quote", () => {
    expect(summarize([risk("R1", "bravo")])).toEqual([
      ["alpha ", []],
      ["bravo", ["R1"]],
      [" charlie delta", []],
    ]);
  });

  it("keeps both risks where quotes overlap, highest severity first", () => {
    const risks = [
      risk("R1", "bravo charlie", { severity: "LOW" }),
      risk("R2", "charlie delta", { severity: "HIGH" }),
    ];

    expect(summarize(risks)).toEqual([
      ["alpha ", []],
      ["bravo ", ["R1"]],
      ["charlie", ["R2", "R1"]],
      [" delta", ["R2"]],
    ]);
  });

  it("ignores quotes that are absent, on another page or null", () => {
    const risks = [
      risk("R1", "echo"),
      risk("R2", "bravo", { page_number: 2 }),
      risk("R3", "bravo", { exact_quote: null }),
    ];

    expect(summarize(risks)).toEqual([[page.text, []]]);
  });
});
