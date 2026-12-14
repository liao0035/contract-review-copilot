import { CircleCheck } from "lucide-react";
import { useId, useState, type FormEvent } from "react";
import type { AuditCertificate } from "../types/contract";
import { ApiError, approveReview } from "../util/api";
import styles from "./ApprovalPanel.module.css";

interface ApprovalPanelProps {
  threadId: string;
  draftEmail: string;
  onApproved: () => void;
}

/** Human-in-the-loop gate: edit the draft, approve once, then lock. */
export default function ApprovalPanel({
  threadId,
  draftEmail,
  onApproved,
}: ApprovalPanelProps) {
  const id = useId();
  const [email, setEmail] = useState(draftEmail);
  const [reviewerName, setReviewerName] = useState("");
  const [isSubmitted, setIsSubmitted] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  // True once the server says this review can no longer be approved.
  const [isClosed, setIsClosed] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [certificate, setCertificate] = useState<AuditCertificate | null>(null);

  const isEmailMissing = isSubmitted && !email.trim();
  const isNameMissing = isSubmitted && !reviewerName.trim();

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setIsSubmitted(true);
    if (!email.trim() || !reviewerName.trim()) return;

    setError(null);
    setIsSaving(true);
    try {
      setCertificate(
        await approveReview(threadId, {
          approved_email_body: email,
          reviewer_name: reviewerName,
        }),
      );
      onApproved();
    } catch (caught) {
      const status = caught instanceof ApiError ? caught.status : 0;
      if (status === 404) {
        setError(
          "This review no longer exists (the server may have restarted). Run the analysis again.",
        );
      } else if (status === 409) {
        setError("This review has already been approved.");
      } else {
        setError(caught instanceof Error ? caught.message : "Approval failed.");
      }
      setIsClosed(status === 404 || status === 409);
    } finally {
      setIsSaving(false);
    }
  };

  const isLocked = certificate !== null;

  return (
    <form className={styles.panel} onSubmit={handleSubmit} noValidate>
      <h2 className={styles.heading}>Human approval</h2>
      <p className={styles.reminder}>
        Check AI-suggested clauses and figures before approving. Nothing is sent
        automatically.
      </p>

      <label htmlFor={`${id}-email`}>Negotiation email</label>
      <textarea
        id={`${id}-email`}
        className={styles.field}
        rows={14}
        value={email}
        readOnly={isLocked || isSaving}
        required
        aria-invalid={isEmailMissing}
        aria-describedby={isEmailMissing ? `${id}-email-error` : undefined}
        onChange={(event) => setEmail(event.target.value)}
      />
      {isEmailMissing && (
        <p id={`${id}-email-error`} className={styles.error}>
          The email body cannot be empty.
        </p>
      )}

      <label htmlFor={`${id}-name`}>Reviewer name</label>
      <input
        id={`${id}-name`}
        className={styles.field}
        autoComplete="name"
        value={reviewerName}
        readOnly={isLocked || isSaving}
        required
        aria-invalid={isNameMissing}
        aria-describedby={isNameMissing ? `${id}-name-error` : undefined}
        onChange={(event) => setReviewerName(event.target.value)}
      />
      {isNameMissing && (
        <p id={`${id}-name-error`} className={styles.error}>
          Enter your name to approve.
        </p>
      )}

      {error && (
        <p className={styles.error} role="alert">
          {error}
        </p>
      )}

      {certificate ? (
        <div className={styles.certificate} role="status">
          <h3 className={styles.heading}>
            <CircleCheck size={18} aria-hidden="true" />
            Audit approved and logged
          </h3>
          <p>Reviewer: {certificate.reviewer_name}</p>
          <p>
            Approved at: {new Date(certificate.approved_at).toLocaleString()}
          </p>
          <p>Risks reviewed: {certificate.risk_count}</p>
          <p>Entities redacted: {certificate.redaction_count}</p>
          <p className={styles.reference}>Reference: {certificate.thread_id}</p>
        </div>
      ) : (
        <button
          type="submit"
          className={styles.approve}
          disabled={isSaving || isClosed}
        >
          {isSaving ? "Approving…" : "Approve & Finalize Audit"}
        </button>
      )}
    </form>
  );
}
