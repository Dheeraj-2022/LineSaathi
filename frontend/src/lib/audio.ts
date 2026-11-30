/** Microphone capture (16 kHz PCM16 via AudioWorklet) and streamed playback of Gemini's 24 kHz PCM16 audio. */
import { frameStats, utteranceMetrics, type FrameStats, type UtteranceMetrics } from "./audiometrics";

const IDLE_FRAMES = 250; // ~10 s of floor noise kept as the noise-floor reference

export class MicCapture {
  private ctx: AudioContext | null = null;
  private stream: MediaStream | null = null;
  private node: AudioWorkletNode | null = null;
  analyser: AnalyserNode | null = null;
  onChunk: ((pcm: ArrayBuffer) => void) | null = null;
  streaming = false;
  // floor-test measurement
  private measuring = false;
  private frames: FrameStats[] = [];
  private idle: number[] = [];
  private startedAt = 0;

  /** Start measuring one push-to-talk utterance. */
  beginUtterance(): void {
    this.frames = [];
    this.measuring = true;
    this.startedAt = performance.now();
  }

  /** Stop measuring and return SNR / level / clipping for the utterance (null if the mic produced nothing). */
  endUtterance(): UtteranceMetrics | null {
    if (!this.measuring) return null;
    this.measuring = false;
    if (!this.frames.length) return null;
    return utteranceMetrics(this.frames, this.idle, performance.now() - this.startedAt);
  }

  private observe(pcm: ArrayBuffer): void {
    const st = frameStats(new Int16Array(pcm));
    if (this.measuring) this.frames.push(st);
    else {
      this.idle.push(st.dbfs);
      if (this.idle.length > IDLE_FRAMES) this.idle.shift();
    }
  }

  async open(): Promise<void> {
    if (this.ctx) return;
    this.stream = await navigator.mediaDevices.getUserMedia({
      audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true },
    });
    this.ctx = new AudioContext();
    await this.ctx.audioWorklet.addModule("/pcm-worklet.js");
    const src = this.ctx.createMediaStreamSource(this.stream);
    // Shop floors are full of low-frequency energy (motors, compressors, 50 Hz hum and harmonics) that carries
    // no speech information; an 80 Hz high-pass removes it before the level meter, the metrics and Gemini.
    const hp = this.ctx.createBiquadFilter();
    hp.type = "highpass";
    hp.frequency.value = 80;
    hp.Q.value = 0.707;
    this.analyser = this.ctx.createAnalyser();
    this.analyser.fftSize = 512;
    this.node = new AudioWorkletNode(this.ctx, "pcm-capture");
    this.node.port.onmessage = (e: MessageEvent<ArrayBuffer>) => {
      this.observe(e.data);
      if (this.streaming) this.onChunk?.(e.data);
    };
    src.connect(hp);
    hp.connect(this.analyser);
    hp.connect(this.node);
  }

  async resume(): Promise<void> {
    if (this.ctx?.state === "suspended") await this.ctx.resume();
  }

  close(): void {
    this.streaming = false;
    this.stream?.getTracks().forEach((t) => t.stop());
    void this.ctx?.close();
    this.ctx = null;
    this.stream = null;
    this.analyser = null;
  }
}

export class PcmPlayer {
  private ctx: AudioContext | null = null;
  private next = 0;
  private sources = new Set<AudioBufferSourceNode>();
  analyser: AnalyserNode | null = null;
  onIdle: (() => void) | null = null;

  private ensure(): AudioContext {
    if (!this.ctx) {
      this.ctx = new AudioContext({ sampleRate: 24000 });
      this.analyser = this.ctx.createAnalyser();
      this.analyser.fftSize = 512;
      this.analyser.connect(this.ctx.destination);
    }
    return this.ctx;
  }

  get playing(): boolean {
    return this.sources.size > 0;
  }

  play(b64: string): void {
    const ctx = this.ensure();
    if (ctx.state === "suspended") void ctx.resume();
    const bin = atob(b64);
    const i16 = new Int16Array(bin.length / 2);
    for (let i = 0; i < i16.length; i++) {
      const lo = bin.charCodeAt(i * 2);
      const hi = bin.charCodeAt(i * 2 + 1);
      const v = (hi << 8) | lo;
      i16[i] = v >= 0x8000 ? v - 0x10000 : v;
    }
    const buf = ctx.createBuffer(1, i16.length, 24000);
    const ch = buf.getChannelData(0);
    for (let i = 0; i < i16.length; i++) ch[i] = i16[i] / 0x8000;
    const src = ctx.createBufferSource();
    src.buffer = buf;
    src.connect(this.analyser!);
    const at = Math.max(ctx.currentTime + 0.02, this.next);
    src.start(at);
    this.next = at + buf.duration;
    this.sources.add(src);
    src.onended = () => {
      this.sources.delete(src);
      if (!this.sources.size) this.onIdle?.();
    };
  }

  /** Audio already handed to the output device keeps playing for this long after stop() (device + browser buffers). */
  get outputLatencyMs(): number {
    if (!this.ctx) return 0;
    return Math.round(((this.ctx.baseLatency ?? 0) + (this.ctx.outputLatency ?? 0)) * 1000);
  }

  /** Barge-in: stop everything queued immediately. */
  stop(): void {
    for (const s of this.sources) {
      try {
        s.stop();
      } catch {
        /* already stopped */
      }
    }
    this.sources.clear();
    this.next = 0;
  }

  close(): void {
    this.stop();
    void this.ctx?.close();
    this.ctx = null;
  }
}

export function toBase64(buf: ArrayBuffer): string {
  const bytes = new Uint8Array(buf);
  let s = "";
  for (let i = 0; i < bytes.length; i++) s += String.fromCharCode(bytes[i]);
  return btoa(s);
}

export function levelOf(an: AnalyserNode | null, data: Uint8Array<ArrayBuffer>): number {
  if (!an) return 0;
  an.getByteTimeDomainData(data);
  let sum = 0;
  for (let i = 0; i < data.length; i++) {
    const v = (data[i] - 128) / 128;
    sum += v * v;
  }
  return Math.min(1, Math.sqrt(sum / data.length) * 4);
}
