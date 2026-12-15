import { useState } from "react";
import type { ReviewItem } from "../types/review";
import AnalysisProgress from "./AnalysisProgress";
import DocumentViewer, { type Focus } from "./DocumentViewer";
import RiskDashboard from "./RiskDashboard";
import styles from "./ReviewWorkspace.module.css";

interface ReviewWorkspaceProps {
  // Omitted before the first review is started.
  item?: ReviewItem;
  isHidden?: boolean;
  onApproved?: (id: string) => void;
  // Asks to remove the entry; the parent confirms with the reviewer first.
  onRemove?: (item: ReviewItem) => void;
}

/** Everything about one review: progress, failure, or the split screen. */
export default function ReviewWorkspace({
  item,
  isHidden = false,
  onApproved,
  onRemove,
}: ReviewWorkspaceProps) {
  // The token lets the same risk be focused again.
  const [focus, setFocus] = useState<Focus | null>(null);

  const handleFocusRisk = (riskId: string) =>
    setFocus((previous) => ({ riskId, token: (previous?.token ?? 0) + 1 }));

  if (item?.status === "analyzing") {
    return (
      <div className={styles.status} hidden={isHidden}>
        <h2 className={styles.title}>Analysing: {item.fileName}</h2>
        <AnalysisProgress />
      </div>
    );
  }

  if (item?.status === "failed") {
    return (
      <div className={styles.status} hidden={isHidden}>
        <div className={styles.error} role="alert">
          <h2 className={styles.title}>Could not analyse “{item.fileName}”</h2>
          <p>{item.error}</p>
        </div>
        <button
          type="button"
          className={styles.remove}
          onClick={() => onRemove?.(item)}
        >
          Remove from list
        </button>
      </div>
    );
  }

  const review = item?.result;

  return (
    <div className={styles.workspace} hidden={isHidden}>
      {item && review && (
        <p className={styles.banner} role="status">
          <strong>{item.fileName}</strong> · PII Redaction Active:{" "}
          {review.redacted_stats.total} sensitive entities masked before AI
          processing
        </p>
      )}
      <div className={styles.panels}>
        <DocumentViewer
          pages={review?.sanitized_pages ?? []}
          risks={review?.risks ?? []}
          focus={focus}
          onSelectRisk={handleFocusRisk}
        />
        {item && review ? (
          <RiskDashboard
            review={review}
            activeRiskId={focus?.riskId ?? null}
            onSelectRisk={handleFocusRisk}
            onApproved={() => onApproved?.(item.id)}
          />
        ) : (
          <p className={styles.empty}>
            Load the sample contract or upload your own to start a review.
          </p>
        )}
      </div>
    </div>
  );
}
