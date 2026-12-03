import { describe, expect, it } from "vitest";
import { detectLanguage, languageTag } from "./language";

// Expected codes were produced by the backend's own app.services.language.detect_language for the same strings,
// so the transcript chips agree with what the agent decided.
const PARITY: [string, string][] = [
  ["Line 3 ka press band, pressure drop. Last month jaisa.", "hi"],
  ["The big press on line 3 stopped, pressure drop", "en"],
  ["ಲೈನ್ 3 ಪ್ರೆಸ್ ನಿಂತಿದೆ, ಪ್ರೆಶರ್ ಡ್ರಾಪ್ ಆಗಿದೆ", "kn"],
  ["லைன் 3 பிரஸ் நின்னுடுச்சு, பிரஷர் டிராப்", "ta"],
  ["లైన్ 3 ప్రెస్ ఆగిపోయింది, ప్రెషర్ డ్రాప్", "te"],
  ["machine chalu aagide", "hi"], // one Hinglish and one Kannada marker: the backend's first maximum wins
  ["The machine is running again", "en"],
  ["ஆமா", "ta"],
  ["machine odudhu", "ta"],
  ["machine nadustondi", "te"],
  ["Haan", "hi"],
  ["Yes", "en"],
  ["लाइन 3 का प्रेस बंद है", "hi"],
  ["dodda press nintide, sari", "kn"],
  // Gemini Live transcript of voice-pack clip S14 (Tamil speaker), 3 Dec 2026: was labelled English
  ["Delta VFD-V la OL2 motor overload alarm vanthiruchu. Load check panrathu thavira vera entha parameter check pannanum?", "ta"],
];

describe("detectLanguage", () => {
  it.each(PARITY)("%s -> %s", (text, code) => expect(detectLanguage(text)).toBe(code));
});

describe("languageTag", () => {
  it("names romanised Hindi as Hinglish", () => expect(languageTag("Line 3 ka press band").label).toBe("Hinglish"));
  it("marks native script mixed with English words as code-switched", () => {
    const t = languageTag("ಲೈನ್ 3 press ನಿಂತಿದೆ");
    expect(t.label).toBe("Kannada + English");
    expect(t.codeSwitched).toBe(true);
  });
  it("labels pure native script plainly", () => expect(languageTag("ஆமா").label).toBe("Tamil"));
  it("labels romanised Dravidian lines", () => expect(languageTag("machine nadustondi").label).toBe("Telugu (romanised)"));
  it("falls back to English", () => expect(languageTag("The machine is running again")).toEqual({ code: "en", label: "English", codeSwitched: false }));
});
