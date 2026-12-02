import { describe, expect, it } from "vitest";
import { duration, inr, speechLang, titleCase } from "./format";
import { toBase64 } from "./audio";

describe("inr", () => {
  it("uses Indian digit grouping", () => {
    expect(inr(18000)).toBe("₹18,000");
    expect(inr(125000)).toBe("₹1,25,000");
    expect(inr(10000000)).toBe("₹1,00,00,000");
  });
  it("handles missing values", () => {
    expect(inr(null)).toBe("—");
    expect(inr(undefined)).toBe("—");
  });
});

describe("duration", () => {
  it("formats minutes", () => {
    expect(duration(144)).toBe("2 h 24 min");
    expect(duration(15)).toBe("15 min");
    expect(duration(null)).toBe("—");
  });
});

describe("speech language", () => {
  it("maps app languages to BCP-47 speech locales", () => {
    expect(speechLang("hi")).toBe("hi-IN");
    expect(speechLang("kn")).toBe("kn-IN");
    expect(speechLang("ta")).toBe("ta-IN");
    expect(speechLang("te")).toBe("te-IN");
    expect(speechLang("xx")).toBe("en-IN");
  });
});

describe("misc", () => {
  it("title-cases snake case", () => expect(titleCase("hydraulic_press")).toBe("Hydraulic Press"));
  it("base64-encodes PCM bytes", () => expect(toBase64(new Uint8Array([1, 2, 3, 255]).buffer)).toBe("AQID/w=="));
});
