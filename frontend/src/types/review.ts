import type { ReviewResult } from "./contract";

/** One entry of the review list. Kept in memory only, never persisted. */
export type ReviewItem = {
  id: string;
  fileName: string;
  startedAt: Date;
} & (
  | { status: "analyzing" }
  | { status: "failed"; error: string }
  | { status: "done"; result: ReviewResult; isApproved: boolean }
);
