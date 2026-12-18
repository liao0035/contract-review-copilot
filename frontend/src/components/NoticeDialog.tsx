import { useEffect, useRef } from "react";
import styles from "./NoticeDialog.module.css";

interface NoticeDialogProps {
  title: string;
  message: string;
  onClose: () => void;
}

/** Modal that tells the reviewer something and has one way out. */
export default function NoticeDialog({
  title,
  message,
  onClose,
}: NoticeDialogProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (dialog && !dialog.open) dialog.showModal();
  }, []);

  return (
    <dialog
      ref={dialogRef}
      className={styles.dialog}
      role="alertdialog"
      aria-labelledby="notice-title"
      aria-describedby="notice-message"
      // Escape closes; the parent then removes the dialog.
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
    >
      <h2 id="notice-title" className={styles.title}>
        {title}
      </h2>
      <p id="notice-message">{message}</p>
      <div className={styles.actions}>
        <button
          type="button"
          className={styles.close}
          autoFocus
          onClick={onClose}
        >
          OK
        </button>
      </div>
    </dialog>
  );
}
