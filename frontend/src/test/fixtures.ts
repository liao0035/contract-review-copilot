import type { ReviewResult, RiskFinding } from "../types/contract";

const PAGE_TEXT =
  "Invoices are due within fifteen (15) days.\n" +
  "This Agreement is governed by the laws of the State of Delaware.";

const delawareRisk: RiskFinding = {
  risk_id: "R1",
  severity: "HIGH",
  category: "Governing Law",
  policy_reference: "Policy 4.2",
  explanation: "Delaware law is not permitted.",
  finding_type: "violation",
  exact_quote: "laws of the State of Delaware",
  page_number: 1,
};

const missingRisk: RiskFinding = {
  risk_id: "R2",
  severity: "LOW",
  category: "Data Residency",
  policy_reference: "Policy 3.1",
  explanation: "No residency commitment.",
  finding_type: "missing_clause",
  exact_quote: null,
  page_number: null,
};

export const review: ReviewResult = {
  thread_id: "abc123",
  status: "WAITING_FOR_APPROVAL",
  redacted_stats: {
    email: 1,
    phone: 1,
    account: 1,
    sin: 0,
    ssn: 0,
    total: 3,
  },
  sanitized_pages: [{ page_number: 1, text: PAGE_TEXT }],
  extracted_terms: {
    vendor_name: "Apex Cloud Analytics Inc.",
    payment_terms_days: 15,
    liability_cap: null,
    termination_notice_days: 90,
    governing_law: "Delaware",
  },
  risks: [delawareRisk, missingRisk],
  needs_review: [],
  draft_email: "Dear vendor",
};

export function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status });
}
