import { afterEach, describe, expect, it, vi } from "vitest";
import { api, ApiError } from "./api";

function respond(status: number, body: string) {
  vi.stubGlobal("localStorage", { getItem: () => null, setItem: () => {}, removeItem: () => {} });
  vi.stubGlobal("fetch", vi.fn(async () => new Response(body, { status })));
}

afterEach(() => vi.unstubAllGlobals());

describe("api error handling", () => {
  it("turns a plain-text 500 into a readable message, not a JSON parse error", async () => {
    respond(500, "Internal Server Error");
    const e = await api.get("/api/audit/verify").catch((x: unknown) => x);
    expect(e).toBeInstanceOf(ApiError);
    expect((e as ApiError).status).toBe(500);
    expect((e as ApiError).message).toMatch(/unexpected error \(500\)/);
    expect((e as ApiError).message).not.toMatch(/JSON|token/);
  });

  it("says unavailable for a gateway error page", async () => {
    respond(503, "<html>Service Unavailable</html>");
    const e = (await api.get("/api/dashboard").catch((x: unknown) => x)) as ApiError;
    expect(e.message).toMatch(/temporarily unavailable/);
  });

  it("keeps the server's JSON message", async () => {
    respond(500, JSON.stringify({ error: "internal", message: "report error id ab12cd34", details: { error_id: "ab12cd34" } }));
    const e = (await api.get("/api/x").catch((x: unknown) => x)) as ApiError;
    expect(e.code).toBe("internal");
    expect(e.message).toBe("report error id ab12cd34");
  });

  it("rejects a 200 that is not JSON", async () => {
    respond(200, "<!doctype html><div id=root></div>");
    const e = (await api.get("/api/x").catch((x: unknown) => x)) as ApiError;
    expect(e.code).toBe("bad_response");
  });

  it("parses normal JSON", async () => {
    respond(200, JSON.stringify({ valid: true, checked: 3 }));
    await expect(api.get("/api/audit/verify")).resolves.toEqual({ valid: true, checked: 3 });
  });
});
