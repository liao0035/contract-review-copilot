import type {
  Approval,
  AuditCertificate,
  ReviewResult,
} from "../types/contract";

const BASE_URL =
  import.meta.env.VITE_API_BASE_URL ??
  (import.meta.env.DEV ? "http://127.0.0.1:8000" : "");

export const MAX_UPLOAD_BYTES = 10 * 1024 * 1024;

export class ApiError extends Error {
  readonly status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

/** Unwraps the `{data}` / `{error: {message}}` envelope. */
async function request<T>(path: string, init: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${BASE_URL}${path}`, init);
  } catch {
    // Status 0: no readable response (server down, or blocked by CORS).
    throw new ApiError(
      "Could not reach the review service. Check that the API is running.",
      0,
    );
  }

  const body = await response.json().catch(() => null);
  if (!response.ok || body?.data === undefined) {
    throw new ApiError(
      body?.error?.message ??
        "The review service returned an invalid response.",
      response.status,
    );
  }
  return body.data as T;
}

/** Reviews the bundled sample contract. */
function analyzeSample(): Promise<ReviewResult> {
  return request("/api/contracts/analyze?use_demo=true", { method: "POST" });
}

function analyzeFile(file: File): Promise<ReviewResult> {
  const form = new FormData();
  form.append("file", file);
  return request("/api/contracts/analyze", { method: "POST", body: form });
}

function approveReview(
  threadId: string,
  approval: Approval,
): Promise<AuditCertificate> {
  return request(`/api/contracts/${encodeURIComponent(threadId)}/approve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(approval),
  });
}

/** Asks the server to forget a review; an id it no longer knows is fine. */
function deleteReview(threadId: string): Promise<void> {
  return request(`/api/contracts/${encodeURIComponent(threadId)}`, {
    method: "DELETE",
  });
}

export { analyzeFile, analyzeSample, approveReview, deleteReview };
