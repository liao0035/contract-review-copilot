import { X } from "lucide-react";
import { useEffect, useRef, type MouseEvent } from "react";
import type { ReviewItem } from "../types/review";
import ReviewListItem from "./ReviewListItem";
import styles from "./ReviewDrawer.module.css";

interface ReviewDrawerProps {
  isOpen: boolean;
  items: ReviewItem[];
  activeId: string | null;
  onSelect: (id: string) => void;
  // Asks to delete; the parent confirms with the reviewer first.
  onDelete: (item: ReviewItem) => void;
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
              onDelete={onDelete}
            />
          ))}
        </ul>
        <p className={styles.note}>
          This list is cleared when the page is reloaded.
        </p>
      </div>
    </dialog>
  );
}
