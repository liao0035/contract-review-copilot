import type { ContractTerms, ReviewResult } from "../types/contract";
import ApprovalPanel from "./ApprovalPanel";
import RiskCard from "./RiskCard";
import styles from "./RiskDashboard.module.css";

interface RiskDashboardProps {
  review: ReviewResult;
  activeRiskId: string | null;
  onSelectRisk: (riskId: string) => void;
  onApproved: () => void;
}

const TERM_LABELS: Record<keyof ContractTerms, string> = {
  vendor_name: "Vendor",
  payment_terms_days: "Payment terms (days)",
  liability_cap: "Liability cap",
  termination_notice_days: "Termination notice (days)",
  governing_law: "Governing law",
};

/** Right panel: status, extracted terms, findings and the approval gate. */
export default function RiskDashboard({
  review,
  activeRiskId,
  onSelectRisk,
  onApproved,
}: RiskDashboardProps) {
  return (
    <section className={styles.dashboard} aria-label="Risk review" tabIndex={0}>
      <h2 className={styles.heading}>Key terms</h2>
      <dl className={styles.terms}>
        {Object.entries(TERM_LABELS).map(([key, label]) => (
          <div key={key}>
            <dt>{label}</dt>
            <dd>
              {review.extracted_terms[key as keyof ContractTerms] ??
                "Not stated"}
            </dd>
          </div>
        ))}
      </dl>

      <h2 className={styles.heading}>Risks ({review.risks.length})</h2>
      {review.risks.length === 0 && <p>No verified risks were found.</p>}
      <ul className={styles.list}>
        {review.risks.map((risk) => (
          <RiskCard
            key={risk.risk_id}
            risk={risk}
            isActive={risk.risk_id === activeRiskId}
            onSelect={onSelectRisk}
          />
        ))}
      </ul>

      {review.needs_review.length > 0 && (
        <>
          <h2 className={styles.heading}>
            Needs manual review ({review.needs_review.length})
          </h2>
          <ul className={styles.list}>
            {review.needs_review.map((item, index) => (
              <li key={index} className={styles.unverified}>
                <strong>{item.policy_reference}</strong>
                <p>{item.explanation}</p>
                {item.claimed_quote && (
                  <p>Claimed quote: “{item.claimed_quote}”</p>
                )}
                <p className={styles.reason}>{item.reason}</p>
              </li>
            ))}
          </ul>
        </>
      )}

      <ApprovalPanel
        key={review.thread_id}
        threadId={review.thread_id}
        draftEmail={review.draft_email}
        onApproved={onApproved}
      />
    </section>
  );
}
