import { Trash2 } from "lucide-react";
import type { ReviewItem } from "../types/review";
import styles from "./ReviewListItem.module.css";

interface ReviewListItemProps {
  item: ReviewItem;
  isActive: boolean;
  onSelect: (id: string) => void;
  onDelete: (item: ReviewItem) => void;
}

function describeStatus(item: ReviewItem): string {
  if (item.status === "analyzing") return "Analysing…";
  if (item.status === "failed") return "Failed";
  return item.isApproved ? "Approved" : "Awaiting approval";
}

/** One row of the review list. A running analysis cannot be deleted. */
export default function ReviewListItem({
  item,
  isActive,
  onSelect,
  onDelete,
}: ReviewListItemProps) {
  return (
    <li className={styles.row} data-active={isActive || undefined}>
      <button
        type="button"
        className={styles.select}
        aria-current={isActive || undefined}
        onClick={() => onSelect(item.id)}
      >
        <span className={styles.name}>{item.fileName}</span>
        <span className={styles.meta} data-status={item.status}>
          {describeStatus(item)} · {item.startedAt.toLocaleTimeString()}
        </span>
      </button>
      {item.status !== "analyzing" && (
        <button
          type="button"
          className={styles.delete}
          aria-label={`Delete ${item.fileName}`}
          onClick={() => onDelete(item)}
        >
          <Trash2 size={16} aria-hidden="true" />
        </button>
      )}
    </li>
  );
}
