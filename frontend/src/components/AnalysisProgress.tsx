import { useEffect, useState } from "react";
import styles from "./AnalysisProgress.module.css";

const STEPS = [
  "Redact personal data",
  "Extract key terms",
  "Audit against corporate policy",
  "Draft negotiation email",
];

/**
 * Waiting state. The API reports no progress, so this lists what happens and
 * counts seconds instead of faking a percentage.
 */
export default function AnalysisProgress() {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    const timer = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => clearInterval(timer);
  }, []);

  return (
    <div className={styles.progress}>
      <p role="status">
        Analysing contract. This usually takes about a minute.
      </p>
      <progress className={styles.bar} aria-label="Analysis in progress" />
      <p className={styles.elapsed}>{seconds}s elapsed</p>
      <ol>
        {STEPS.map((step) => (
          <li key={step}>{step}</li>
        ))}
      </ol>
    </div>
  );
}
