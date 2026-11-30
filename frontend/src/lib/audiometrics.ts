/** Per-utterance audio quality, measured on the tablet for floor-test evidence (pure functions, unit-tested). */

export interface FrameStats { dbfs: number; clipped: number; samples: number }

export interface UtteranceMetrics {
  snr_db: number | null;
  speech_dbfs: number | null;
  noise_dbfs: number | null;
  clipped_pct: number;
  duration_ms: number;
  noise_source: "idle" | "in_utterance" | "none";
}

const CLIP = 32000; // |sample| at or above this is treated as clipped (int16 full scale is 32767)
export const MIN_IDLE_FRAMES = 25; // ~1 s of 40 ms frames before the press

/** Level of one PCM16 frame in dBFS, plus how many samples are clipped. */
export function frameStats(pcm: Int16Array): FrameStats {
  let sum = 0;
  let clipped = 0;
  for (let i = 0; i < pcm.length; i++) {
    const v = pcm[i];
    sum += v * v;
    if (v >= CLIP || v <= -CLIP) clipped++;
  }
  const rms = pcm.length ? Math.sqrt(sum / pcm.length) / 32768 : 0;
  return { dbfs: 20 * Math.log10(rms + 1e-9), clipped, samples: pcm.length };
}

export function percentile(values: number[], q: number): number | null {
  if (!values.length) return null;
  const v = [...values].sort((a, b) => a - b);
  return v[Math.min(v.length - 1, Math.round(q * (v.length - 1)))];
}

const r1 = (x: number | null) => (x == null ? null : Math.round(x * 10) / 10);

/**
 * Speech level = 90th percentile of the utterance's frames. Noise floor = 20th percentile of the frames heard
 * while nobody was pressing (the floor itself), or, before enough idle audio exists, the quietest 10% of the
 * utterance (pauses between words). SNR is measured after the browser's own noise suppression.
 */
export function utteranceMetrics(frames: FrameStats[], idleDb: number[], durationMs: number): UtteranceMetrics {
  const speech = percentile(frames.map((f) => f.dbfs), 0.9);
  let noise: number | null = null;
  let source: UtteranceMetrics["noise_source"] = "none";
  if (idleDb.length >= MIN_IDLE_FRAMES) {
    noise = percentile(idleDb, 0.2);
    source = "idle";
  } else if (frames.length >= 10) {
    noise = percentile(frames.map((f) => f.dbfs), 0.1);
    source = "in_utterance";
  }
  const samples = frames.reduce((s, f) => s + f.samples, 0);
  const clipped = frames.reduce((s, f) => s + f.clipped, 0);
  return {
    snr_db: speech != null && noise != null ? r1(speech - noise) : null,
    speech_dbfs: r1(speech),
    noise_dbfs: r1(noise),
    clipped_pct: samples ? r1((100 * clipped) / samples)! : 0,
    duration_ms: Math.round(durationMs),
    noise_source: source,
  };
}

/** Advice shown to the technician after an utterance (null when the capture looks fine). */
export function captureAdvice(m: UtteranceMetrics): string | null {
  if (m.clipped_pct > 2) return "Too loud: hold the tablet a little further away.";
  if (m.snr_db != null && m.snr_db < 5) return "Very noisy here: hold the tablet close to your mouth or step away from the machine.";
  return null;
}
