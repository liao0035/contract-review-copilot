import { FileUp, FlaskConical, Menu, ShieldCheck } from "lucide-react";
import type { ChangeEvent } from "react";
import styles from "./Header.module.css";

interface HeaderProps {
  isBusy: boolean;
  reviewCount: number;
  onOpenMenu: () => void;
  onLoadSample: () => void;
  onUpload: (file: File) => void;
}

/** Top bar with the PII shield badge and the two ways to start a review. */
export default function Header({
  isBusy,
  reviewCount,
  onOpenMenu,
  onLoadSample,
  onUpload,
}: HeaderProps) {
  const handleChange = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    // Reset so choosing the same file again still fires a change.
    event.target.value = "";
    if (file) onUpload(file);
  };

  return (
    <header className={styles.header}>
      <div className={styles.brand}>
        <button
          type="button"
          className={styles.menu}
          aria-label={`Open review list (${reviewCount})`}
          aria-haspopup="dialog"
          onClick={onOpenMenu}
        >
          <Menu size={20} aria-hidden="true" />
          {reviewCount > 0 && (
            <span className={styles.count} aria-hidden="true">
              {reviewCount}
            </span>
          )}
        </button>
        <h1 className={styles.title}>Contract Review Copilot</h1>
        <span className={styles.badge}>
          <ShieldCheck size={16} aria-hidden="true" />
          PII Security Shield
        </span>
      </div>
      <div className={styles.actions}>
        <button
          type="button"
          className={styles.primary}
          disabled={isBusy}
          onClick={onLoadSample}
        >
          <FlaskConical size={16} aria-hidden="true" />
          Load Sample Vendor Contract
        </button>
        <label className={styles.upload}>
          <FileUp size={16} aria-hidden="true" />
          Upload PDF/TXT
          <input
            type="file"
            className={styles.fileInput}
            accept=".pdf,.txt"
            disabled={isBusy}
            onChange={handleChange}
          />
        </label>
      </div>
    </header>
  );
}
