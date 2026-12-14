import { X } from "lucide-react";
import { useEffect, useRef, useState, type MouseEvent } from "react";
import type { ReviewItem } from "../types/review";
import ConfirmDialog from "./ConfirmDialog";
import ReviewListItem from "./ReviewListItem";
import styles from "./ReviewDrawer.module.css";

interface ReviewDrawerProps {
  isOpen: boolean;
  items: ReviewItem[];
  activeId: string | null;
  onSelect: (id: string) => void;
  onDelete: (id: string) => void;
  onClose: () => void;
}

/** Slide-in list of this session's reviews, newest first. */
export default function ReviewDrawer({
  isOpen,
  items,
  activeId,
  onSelect,
  onDelete,
  onClose,
}: ReviewDrawerProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const [pending, setPending] = useState<ReviewItem | null>(null);

  // Only an unapproved review holds work that deleting would lose.
  const requestDelete = (item: ReviewItem) => {
    if (item.status === "done" && !item.isApproved) setPending(item);
    else onDelete(item.id);
  };

  // A modal dialog brings Escape, focus handling and an inert background.
  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (isOpen && !dialog.open) dialog.showModal();
    else if (!isOpen && dialog.open) dialog.close();
  }, [isOpen]);

  // Clicks on the backdrop target the dialog element itself.
  const handleClick = (event: MouseEvent) => {
    if (event.target === dialogRef.current) onClose();
  };

  return (
    <>
      <dialog
        ref={dialogRef}
        className={styles.drawer}
        aria-labelledby="review-drawer-title"
        onClose={onClose}
        onClick={handleClick}
      >
        <div className={styles.sheet}>
          <div className={styles.head}>
            <h2 id="review-drawer-title" className={styles.title}>
              Reviews
            </h2>
            <button
              type="button"
              className={styles.close}
              aria-label="Close review list"
              onClick={onClose}
            >
              <X size={18} aria-hidden="true" />
            </button>
          </div>
          {items.length === 0 && (
            <p className={styles.meta}>No contracts analysed yet.</p>
          )}
          <ul className={styles.list}>
            {items.map((item) => (
              <ReviewListItem
                key={item.id}
                item={item}
                isActive={item.id === activeId}
                onSelect={(id) => {
                  onSelect(id);
                  onClose();
                }}
                onDelete={requestDelete}
              />
            ))}
          </ul>
          <p className={styles.note}>
            This list is cleared when the page is reloaded.
          </p>
        </div>
      </dialog>
      {pending && (
        <ConfirmDialog
          title="Delete this review?"
          message={`“${pending.fileName}” has not been approved. Your edits to the email will be lost.`}
          confirmLabel="Delete"
          onConfirm={() => {
            onDelete(pending.id);
            setPending(null);
          }}
          onCancel={() => setPending(null)}
        />
      )}
    </>
  );
}
