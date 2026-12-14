import { describe, expect, it, vi } from "vitest";
import { jsonResponse, review } from "../test/fixtures";
import { analyzeSample } from "./api";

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
