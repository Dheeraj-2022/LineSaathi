/** Browser speech (fallback when Gemini Live is not configured): Web Speech API recognition + speechSynthesis. */

interface SRResult { isFinal: boolean; 0: { transcript: string } }
interface SREvent { resultIndex: number; results: ArrayLike<SRResult> }
interface SpeechRecognitionLike {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  maxAlternatives: number;
  onresult: ((e: SREvent) => void) | null;
  onerror: ((e: { error: string }) => void) | null;
  onend: (() => void) | null;
  start(): void;
  stop(): void;
  abort(): void;
}

type SRCtor = new () => SpeechRecognitionLike;

export function recognitionSupported(): boolean {
  const w = window as unknown as { SpeechRecognition?: SRCtor; webkitSpeechRecognition?: SRCtor };
  return !!(w.SpeechRecognition ?? w.webkitSpeechRecognition);
}

export class Recognizer {
  private rec: SpeechRecognitionLike | null = null;
  private finalText = "";
  onInterim: ((t: string) => void) | null = null;
  onFinal: ((t: string) => void) | null = null;
  onError: ((msg: string) => void) | null = null;

  start(lang: string): void {
    const w = window as unknown as { SpeechRecognition?: SRCtor; webkitSpeechRecognition?: SRCtor };
    const Ctor = w.SpeechRecognition ?? w.webkitSpeechRecognition;
    if (!Ctor) {
      this.onError?.("Speech recognition is not available in this browser. Use Chrome or Edge, or type below.");
      return;
    }
    this.finalText = "";
    const rec = new Ctor();
    rec.lang = lang;
    rec.interimResults = true;
    rec.continuous = true;
    rec.maxAlternatives = 1;
    rec.onresult = (e) => {
      let interim = "";
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const r = e.results[i];
        if (r.isFinal) this.finalText += r[0].transcript + " ";
        else interim += r[0].transcript;
      }
      this.onInterim?.((this.finalText + interim).trim());
    };
    rec.onerror = (e) => {
      if (e.error !== "aborted" && e.error !== "no-speech") this.onError?.(`Speech recognition error: ${e.error}`);
    };
    rec.onend = () => {
      const t = this.finalText.trim();
      this.rec = null;
      if (t) this.onFinal?.(t);
    };
    this.rec = rec;
    rec.start();
  }

  /** Release of the push-to-talk button: finish and deliver the final text. */
  stop(): void {
    this.rec?.stop();
  }

  abort(): void {
    this.finalText = "";
    this.rec?.abort();
  }
}

export function speak(text: string, lang: string, onEnd?: () => void): void {
  if (!("speechSynthesis" in window)) {
    onEnd?.();
    return;
  }
  window.speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text.replace(/₹/g, "rupees "));
  u.lang = lang;
  const voice = window.speechSynthesis.getVoices().find((v) => v.lang === lang) ?? window.speechSynthesis.getVoices().find((v) => v.lang.startsWith(lang.slice(0, 2)));
  if (voice) u.voice = voice;
  u.rate = 1.02;
  u.onend = () => onEnd?.();
  u.onerror = () => onEnd?.();
  window.speechSynthesis.speak(u);
}

export function stopSpeaking(): void {
  if ("speechSynthesis" in window) window.speechSynthesis.cancel();
}
