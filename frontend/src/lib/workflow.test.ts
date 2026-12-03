import { describe, expect, it } from "vitest";
import type { WOStateName } from "./types";
import { openLineIndex, progressOf, proposerLabel, severityRank, stageCounts, stageOf, STEPS, stepIndex, toolInfo } from "./workflow";

describe("openLineIndex", () => {
  const T = (role: string, final: boolean) => ({ role, final });
  it("finds the speaker's open line even after the other speaker started (Gemini Live interleaving)", () => {
    expect(openLineIndex([T("technician", false), T("agent", false)], "technician")).toBe(0);
    expect(openLineIndex([T("technician", false), T("agent", false)], "agent")).toBe(1);
  });
  it("opens a new line once the speaker's last line is final", () => {
    expect(openLineIndex([T("technician", true), T("agent", false)], "technician")).toBe(-1);
    expect(openLineIndex([T("technician", false), T("technician", true)], "technician")).toBe(-1);
    expect(openLineIndex([], "agent")).toBe(-1);
  });
});

describe("proposerLabel", () => {
  it("credits Gemini only for Gemini sessions", () => {
    expect(proposerLabel("gemini_live")).toEqual({ label: "Gemini Live", ai: true });
    expect(proposerLabel("gemini_text").ai).toBe(true);
    expect(proposerLabel("offline")).toEqual({ label: "Offline agent", ai: false });
    expect(proposerLabel("technician-ui")).toEqual({ label: "Technician", ai: false });
    expect(proposerLabel(undefined).ai).toBe(false);
  });
});

const ALL: WOStateName[] = ["REPORTED", "ASSET_IDENTIFIED", "HISTORY_RETRIEVED", "DIAGNOSIS_PROPOSED", "INVENTORY_CHECKED",
  "ACTION_AWAITING_CONFIRMATION", "APPROVAL_PENDING", "APPROVED", "REJECTED", "EXECUTION_PENDING", "EXECUTED",
  "RESTART_PENDING", "VERIFIED", "CLOSED", "EXECUTION_FAILED", "RESTART_FAILED", "CANCELLED"];

describe("lifecycle steps", () => {
  it("places every state except CANCELLED on exactly one step", () => {
    for (const s of ALL) {
      const hits = STEPS.filter((st) => st.states.includes(s)).length;
      expect(hits, s).toBe(s === "CANCELLED" ? 0 : 1);
    }
  });
  it("orders progress from report to close", () => {
    expect(stepIndex("REPORTED")).toBe(0);
    expect(stepIndex("CLOSED")).toBe(STEPS.length - 1);
    expect(progressOf({ state: "CLOSED" })).toBe(1);
    expect(progressOf({ state: "APPROVAL_PENDING" })).toBeGreaterThan(progressOf({ state: "INVENTORY_CHECKED" }));
  });
});

describe("pipeline stages", () => {
  it("covers every open state and no closed one", () => {
    for (const s of ALL) {
      const open = s !== "CLOSED" && s !== "CANCELLED";
      expect(stageOf(s) !== null, s).toBe(open);
    }
  });
  it("counts open work orders per stage", () => {
    const c = stageCounts([{ state: "APPROVAL_PENDING" }, { state: "REPORTED" }, { state: "RESTART_PENDING" }, { state: "CLOSED" }]);
    expect(Object.fromEntries(c.map((x) => [x.key, x.count]))).toEqual({ diagnose: 1, confirm: 0, approval: 1, execute: 0, restart: 1 });
  });
});

describe("misc", () => {
  it("ranks severity", () => expect(severityRank("critical")).toBeGreaterThan(severityRank("low")));
  it("labels tools and their side of the trust boundary", () => {
    expect(toolInfo("confirm_pending_action").kind).toBe("commit");
    expect(toolInfo("propose_purchase_request").kind).toBe("propose");
    expect(toolInfo("unknown_tool").label).toBe("unknown tool");
  });
});
