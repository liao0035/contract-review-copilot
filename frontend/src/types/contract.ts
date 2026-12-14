// Mirrors backend/app/domain. Field names stay snake_case to match the API.

export type Severity = "HIGH" | "MEDIUM" | "LOW";

export interface Page {
  page_number: number;
  text: string;
}

export interface RedactionStats {
  email: number;
  phone: number;
  account: number;
  sin: number;
  ssn: number;
  total: number;
}

export interface ContractTerms {
  vendor_name: string | null;
  payment_terms_days: number | null;
  liability_cap: string | null;
  termination_notice_days: number | null;
  governing_law: string | null;
}

export interface RiskFinding {
  risk_id: string;
  severity: Severity;
  category: string;
  policy_reference: string;
  explanation: string;
  finding_type: "violation" | "missing_clause";
  // Both are null only for a missing clause.
  exact_quote: string | null;
  page_number: number | null;
}

export interface UnverifiedFinding {
  policy_reference: string;
  explanation: string;
  claimed_quote: string | null;
  reason: string;
}

export interface ReviewResult {
  thread_id: string;
  status: "WAITING_FOR_APPROVAL";
  redacted_stats: RedactionStats;
  sanitized_pages: Page[];
  extracted_terms: ContractTerms;
  risks: RiskFinding[];
  needs_review: UnverifiedFinding[];
  draft_email: string;
}

export interface Approval {
  approved_email_body: string;
  reviewer_name: string;
}

export interface AuditCertificate {
  thread_id: string;
  status: "APPROVED_AND_LOGGED";
  reviewer_name: string;
  approved_email_body: string;
  approved_at: string;
  risk_count: number;
  redaction_count: number;
}
