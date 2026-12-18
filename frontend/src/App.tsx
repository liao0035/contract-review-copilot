import { useRef, useState } from "react";
import styles from "./App.module.css";
import ConfirmDialog from "./components/ConfirmDialog";
import Header from "./components/Header";
import NoticeDialog from "./components/NoticeDialog";
import ReviewDrawer from "./components/ReviewDrawer";
import ReviewWorkspace from "./components/ReviewWorkspace";
import type { ReviewResult } from "./types/contract";
import type { ReviewItem } from "./types/review";
import {
  ApiError,
  MAX_UPLOAD_BYTES,
  NOTICE_TITLES,
  analyzeFile,
  analyzeSample,
  deleteReview,
} from "./util/api";

const SAMPLE_FILE_NAME = "sample_vendor_contract.txt";

/** Why a file cannot be sent at all, or null if it can. */
function findUploadProblem(file: File): string | null {
  if (!/\.(pdf|txt)$/i.test(file.name)) {
    return "Only PDF and TXT files are supported. Convert the document and upload it again.";
  }
  if (file.size > MAX_UPLOAD_BYTES) {
    return "The file is larger than 10 MiB. Reduce its size (for example, compress images) and upload it again.";
  }
  return null;
}

/** What deleting this entry costs the reviewer. */
function describeDeletion(item: ReviewItem): string {
  if (item.status === "done" && !item.isApproved) {
    return `“${item.fileName}” has not been approved. Your edits to the email will be lost.`;
  }
  return `“${item.fileName}” will be removed from this list.`;
}

/** Holds every review of this session and shows one at a time. */
export default function App() {
  const [items, setItems] = useState<ReviewItem[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [isDrawerOpen, setIsDrawerOpen] = useState(false);
  // The entry the reviewer is being asked to delete, if any.
  const [pendingDeletion, setPendingDeletion] = useState<ReviewItem | null>(
    null,
  );
  // What the open notice modal says, if one is open.
  const [notice, setNotice] = useState<{
    title: string;
    message: string;
  } | null>(null);
  const nextId = useRef(1);

  const isAnalyzing = items.some((item) => item.status === "analyzing");

  const updateItem = (next: ReviewItem) =>
    setItems((list) => list.map((item) => (item.id === next.id ? next : item)));

  const addItem = (fileName: string) => {
    const base = {
      id: `review-${nextId.current++}`,
      fileName,
      startedAt: new Date(),
    };
    setActiveId(base.id);
    return base;
  };

  const runAnalysis = async (
    fileName: string,
    analyze: () => Promise<ReviewResult>,
  ) => {
    const base = addItem(fileName);
    setItems((list) => [{ ...base, status: "analyzing" }, ...list]);
    try {
      const result = await analyze();
      updateItem({ ...base, status: "done", result, isApproved: false });
    } catch (caught) {
      const error =
        caught instanceof Error ? caught.message : "Analysis failed.";
      // The entry still shows the failure; the modal makes sure it is seen.
      const title =
        caught instanceof ApiError && caught.code
          ? NOTICE_TITLES[caught.code]
          : undefined;
      if (title) setNotice({ title, message: error });
      updateItem({ ...base, status: "failed", error });
    }
  };

  const handleUpload = (file: File) => {
    const error = findUploadProblem(file);
    if (!error) {
      runAnalysis(file.name, () => analyzeFile(file));
      return;
    }
    const base = addItem(file.name);
    setItems((list) => [{ ...base, status: "failed", error }, ...list]);
  };

  const handleApproved = (id: string) =>
    setItems((list) =>
      list.map((item) =>
        item.id === id && item.status === "done"
          ? { ...item, isApproved: true }
          : item,
      ),
    );

  const handleRemove = (id: string) => {
    const removed = items.find((item) => item.id === id);
    // Only a finished review has a server-side record. Best effort: the list
    // is cleared either way, and a server restart also wipes its memory.
    if (removed?.status === "done") {
      deleteReview(removed.result.thread_id).catch(() => {});
    }
    const remaining = items.filter((item) => item.id !== id);
    setItems(remaining);
    if (id === activeId) {
      const fallback = remaining.find((item) => item.status === "done");
      setActiveId(fallback?.id ?? null);
    }
  };

  return (
    <div className={styles.app}>
      <Header
        isBusy={isAnalyzing}
        reviewCount={items.length}
        onOpenMenu={() => setIsDrawerOpen(true)}
        onLoadSample={() => runAnalysis(SAMPLE_FILE_NAME, analyzeSample)}
        onUpload={handleUpload}
      />
      <ReviewDrawer
        isOpen={isDrawerOpen}
        items={items}
        activeId={activeId}
        onSelect={setActiveId}
        onDelete={setPendingDeletion}
        onClose={() => setIsDrawerOpen(false)}
      />
      <main className={styles.main}>
        {activeId === null && <ReviewWorkspace />}
        {/* Hidden, not unmounted, so each review keeps its unsaved edits. */}
        {items.map((item) => (
          <ReviewWorkspace
            key={item.id}
            item={item}
            isHidden={item.id !== activeId}
            onApproved={handleApproved}
            onRemove={setPendingDeletion}
          />
        ))}
      </main>
      {pendingDeletion && (
        <ConfirmDialog
          title="Delete this review?"
          message={describeDeletion(pendingDeletion)}
          confirmLabel="Delete"
          onConfirm={() => {
            handleRemove(pendingDeletion.id);
            setPendingDeletion(null);
          }}
          onCancel={() => setPendingDeletion(null)}
        />
      )}
      {notice && (
        <NoticeDialog
          title={notice.title}
          message={notice.message}
          onClose={() => setNotice(null)}
        />
      )}
    </div>
  );
}
