import { describe, expect, it, vi } from "vitest";
import { jsonResponse, review } from "../test/fixtures";
import { analyzeSample, deleteReview } from "./api";

const stubFetch = (implementation: () => Promise<Response>) =>
  vi.stubGlobal("fetch", vi.fn(implementation));

describe("api", () => {
  it("unwraps the data envelope", async () => {
    stubFetch(async () => jsonResponse({ data: review }));

    await expect(analyzeSample()).resolves.toEqual(review);
  });

  it("surfaces the server's error message and status", async () => {
    stubFetch(async () =>
      jsonResponse({ error: { message: "LLM request failed." } }, 502),
    );

    await expect(analyzeSample()).rejects.toMatchObject({
      message: "LLM request failed.",
      status: 502,
    });
  });

  it("exposes the kind of failure the server reports", async () => {
    stubFetch(async () =>
      jsonResponse(
        { error: { message: "Used up.", code: "quota_exceeded" } },
        429,
      ),
    );

    await expect(analyzeSample()).rejects.toMatchObject({
      status: 429,
      code: "quota_exceeded",
    });
  });

  it("has no failure kind when the server gives none", async () => {
    stubFetch(async () => jsonResponse({ error: { message: "Nope." } }, 502));

    await expect(analyzeSample()).rejects.toMatchObject({ code: null });
  });

  it("deletes a review with an empty data envelope", async () => {
    const fetchMock = vi.fn(async () => jsonResponse({ data: null }));
    vi.stubGlobal("fetch", fetchMock);

    await expect(deleteReview("abc 1")).resolves.toBeNull();

    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining("/api/contracts/abc%201"),
      { method: "DELETE" },
    );
  });

  it("rejects a response that is not JSON", async () => {
    stubFetch(async () => new Response("<html>", { status: 200 }));

    await expect(analyzeSample()).rejects.toThrow("invalid response");
  });

  it("reports an unreachable service", async () => {
    stubFetch(async () => {
      throw new TypeError("Failed to fetch");
    });

    await expect(analyzeSample()).rejects.toMatchObject({ status: 0 });
  });
});
