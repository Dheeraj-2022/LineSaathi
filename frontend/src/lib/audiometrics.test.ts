import { describe, expect, it } from "vitest";
import { captureAdvice, frameStats, MIN_IDLE_FRAMES, utteranceMetrics } from "./audiometrics";

const tone = (amp: number, n = 640) => Int16Array.from({ length: n }, (_, i) => Math.round(amp * Math.sin(i / 3)));

describe("audio metrics", () => {
  it("measures frame level in dBFS and clipping", () => {
    const loud = frameStats(tone(32767));
    expect(loud.dbfs).toBeGreaterThan(-4);
    expect(loud.clipped).toBeGreaterThan(0);
    const quiet = frameStats(tone(328));
    expect(quiet.dbfs).toBeLessThan(-40);
    expect(quiet.clipped).toBe(0);
  });

  it("uses the idle floor noise when enough of it was heard", () => {
    const speech = Array.from({ length: 50 }, () => frameStats(tone(8000)));
    const idle = Array.from({ length: MIN_IDLE_FRAMES }, () => frameStats(tone(800)).dbfs);
    const m = utteranceMetrics(speech, idle, 2000);
    expect(m.noise_source).toBe("idle");
    expect(m.snr_db).toBeCloseTo(20, 0);
    expect(captureAdvice(m)).toBeNull();
  });

  it("falls back to pauses inside the utterance and flags noisy capture", () => {
    const frames = [...Array.from({ length: 30 }, () => frameStats(tone(4000))), ...Array.from({ length: 10 }, () => frameStats(tone(3000)))];
    const m = utteranceMetrics(frames, [], 1600);
    expect(m.noise_source).toBe("in_utterance");
    expect(m.snr_db!).toBeLessThan(5);
    expect(captureAdvice(m)).toMatch(/noisy/);
  });
});
