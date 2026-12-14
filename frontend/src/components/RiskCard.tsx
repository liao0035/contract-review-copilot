import { useEffect, useRef } from "react";
import type { RiskFinding } from "../types/contract";
import styles from "./RiskCard.module.css";

interface RiskCardProps {
  risk: RiskFinding;
  isActive: boolean;
  onSelect: (riskId: string) => void;
}

/** One verified finding. Clicking it reveals the quote in the contract. */
export default function RiskCard({ risk, isActive, onSelect }: RiskCardProps) {
  const cardRef = useRef<HTMLLIElement>(null);

  // Keeps the card visible when it is picked from a highlight.
  useEffect(() => {
    if (isActive) cardRef.current?.scrollIntoView?.({ block: "nearest" });
  }, [isActive]);

  return (
    <li
      ref={cardRef}
      className={styles.card}
      data-severity={risk.severity}
      data-active={isActive || undefined}
    >
      <div className={styles.meta}>
        <span className={styles.severity}>{risk.severity}</span>
        <span>
          {risk.risk_id} · {risk.policy_reference}
        </span>
        {risk.page_number !== null && <span>Page {risk.page_number}</span>}
      </div>
      <h3 className={styles.title}>
        {risk.exact_quote ? (
          <button
            type="button"
            className={styles.locate}
            aria-current={isActive || undefined}
            onClick={() => onSelect(risk.risk_id)}
          >
            {risk.category}
          </button>
        ) : (
          risk.category
        )}
      </h3>
      <p>{risk.explanation}</p>
      {risk.exact_quote ? (
        <blockquote className={styles.quote}>{risk.exact_quote}</blockquote>
      ) : (
        <p className={styles.missing}>Not stated in contract</p>
      )}
    </li>
  );
}
