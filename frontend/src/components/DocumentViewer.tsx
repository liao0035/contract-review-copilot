import { useEffect, useRef, type KeyboardEvent } from "react";
import type { Page, RiskFinding } from "../types/contract";
import { buildSegments } from "../util/highlight";
import styles from "./DocumentViewer.module.css";

export interface Focus {
  riskId: string;
  token: number;
}

interface DocumentViewerProps {
  pages: Page[];
  risks: RiskFinding[];
  focus: Focus | null;
  onSelectRisk: (riskId: string) => void;
}

/** Left panel: redacted contract text with clickable risk highlights. */
export default function DocumentViewer({
  pages,
  risks,
  focus,
  onSelectRisk,
}: DocumentViewerProps) {
  const containerRef = useRef<HTMLElement>(null);

  // Scroll to the quote first, then pulse it once it is on screen.
  useEffect(() => {
    const container = containerRef.current;
    if (!container || !focus) return;
    let isStale = false;

    const reveal = async () => {
      const marks = [...container.querySelectorAll<HTMLElement>("mark")];
      marks.forEach((mark) => mark.removeAttribute("data-pulse"));
      const targets = marks.filter((mark) =>
        mark.dataset.risks?.split(" ").includes(focus.riskId),
      );
      await targets[0]?.scrollIntoView?.({ block: "center" });
      if (isStale) return;
      targets.forEach((mark) => {
        // Reading layout restarts the animation on a repeated click.
        void mark.offsetWidth;
        mark.setAttribute("data-pulse", "true");
      });
    };

    reveal();
    return () => {
      isStale = true;
    };
  }, [focus]);

  const handleKeyDown = (event: KeyboardEvent, riskId: string) => {
    if (event.key !== "Enter" && event.key !== " ") return;
    event.preventDefault();
    onSelectRisk(riskId);
  };

  return (
    <section
      ref={containerRef}
      className={styles.viewer}
      aria-label="Contract document"
      tabIndex={0}
    >
      {pages.length === 0 && (
        <p className={styles.empty}>
          The redacted contract appears here after analysis.
        </p>
      )}
      {pages.map((page) => (
        <article key={page.page_number} className={styles.page}>
          <h2 className={styles.pageNumber}>Page {page.page_number}</h2>
          <p className={styles.text}>
            {buildSegments(page, risks).map((segment) => {
              const [top] = segment.risks;
              if (!top) return segment.text;
              return (
                <mark
                  key={segment.start}
                  className={styles.highlight}
                  data-severity={top.severity}
                  data-risks={segment.risks.map((r) => r.risk_id).join(" ")}
                  role="button"
                  tabIndex={0}
                  title={segment.risks
                    .map((r) => `${r.risk_id} ${r.severity}: ${r.category}`)
                    .join("\n")}
                  onClick={() => onSelectRisk(top.risk_id)}
                  onKeyDown={(event) => handleKeyDown(event, top.risk_id)}
                >
                  {segment.text}
                </mark>
              );
            })}
          </p>
        </article>
      ))}
    </section>
  );
}
