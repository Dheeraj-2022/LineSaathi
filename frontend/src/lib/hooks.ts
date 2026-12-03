import { useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError, wsUrl } from "./api";

export interface Loadable<T> {
  data: T | null;
  error: string | null;
  loading: boolean;
  reload: () => Promise<void>;
  setData: (d: T) => void;
}

/** Fetches `path`; refetches when `path` changes or on reload(). `path=null` skips. */
export function useApi<T>(path: string | null): Loadable<T> {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(!!path);
  const seq = useRef(0);

  const reload = useCallback(async () => {
    if (!path) return;
    const my = ++seq.current;
    setLoading(true);
    try {
      const d = await api.get<T>(path);
      if (my === seq.current) {
        setData(d);
        setError(null);
      }
    } catch (e) {
      if (my === seq.current) setError(e instanceof ApiError ? e.message : String(e));
    } finally {
      if (my === seq.current) setLoading(false);
    }
  }, [path]);

  useEffect(() => {
    void reload();
  }, [reload]);

  return { data, error, loading, reload, setData };
}

export interface LiveEvent {
  type: string;
  work_order_id?: string | null;
  work_order_number?: string | null;
  state?: string | null;
  approval_id?: string;
  decision?: string;
  decided_by?: string;
  amount?: number;
  purchase_request_number?: string | null;
}

/**
 * One shared /ws/events connection for every subscriber (the shell and the page each subscribe). It reconnects with
 * backoff, and closes only after a short grace period once nobody listens, so page changes (and React StrictMode's
 * mount-unmount-mount in development) reuse the socket instead of opening and aborting one each time.
 */
const eventsHub = {
  ws: null as WebSocket | null,
  url: "",
  connected: false,
  retry: 1000,
  retryTimer: undefined as number | undefined,
  closeTimer: undefined as number | undefined,
  listeners: new Set<(e: LiveEvent) => void>(),
  watchers: new Set<(connected: boolean) => void>(),
};

function setHubConnected(c: boolean) {
  eventsHub.connected = c;
  eventsHub.watchers.forEach((w) => w(c));
}

function hubConnect() {
  window.clearTimeout(eventsHub.retryTimer);
  eventsHub.retryTimer = undefined;
  const url = wsUrl("/ws/events");
  const ws = new WebSocket(url);
  eventsHub.ws = ws;
  eventsHub.url = url;
  ws.onopen = () => {
    eventsHub.retry = 1000;
    setHubConnected(true);
  };
  ws.onmessage = (m) => {
    try {
      const ev = JSON.parse(m.data as string) as LiveEvent;
      if (ev.type !== "hello") eventsHub.listeners.forEach((l) => l(ev));
    } catch {
      /* ignore malformed */
    }
  };
  ws.onclose = () => {
    if (eventsHub.ws !== ws) return; // replaced on purpose (stopped, or the token changed)
    eventsHub.ws = null;
    setHubConnected(false);
    if (eventsHub.listeners.size) {
      eventsHub.retry = Math.min(eventsHub.retry * 2, 15000);
      eventsHub.retryTimer = window.setTimeout(hubConnect, eventsHub.retry);
    }
  };
}

function hubStop() {
  window.clearTimeout(eventsHub.retryTimer);
  eventsHub.retryTimer = undefined;
  const ws = eventsHub.ws;
  eventsHub.ws = null;
  if (ws?.readyState === WebSocket.CONNECTING) ws.onopen = () => ws.close(); // finish the handshake, then close cleanly
  else ws?.close();
  setHubConnected(false);
}

function hubSubscribe(listener: (e: LiveEvent) => void, watcher: (connected: boolean) => void): () => void {
  window.clearTimeout(eventsHub.closeTimer);
  eventsHub.listeners.add(listener);
  eventsHub.watchers.add(watcher);
  if (eventsHub.ws && eventsHub.url !== wsUrl("/ws/events")) hubStop(); // signed in as someone else
  if (!eventsHub.ws && eventsHub.retryTimer === undefined) hubConnect();
  return () => {
    eventsHub.listeners.delete(listener);
    eventsHub.watchers.delete(watcher);
    if (!eventsHub.listeners.size) {
      window.clearTimeout(eventsHub.closeTimer);
      eventsHub.closeTimer = window.setTimeout(() => { if (!eventsHub.listeners.size) hubStop(); }, 3000);
    }
  };
}

/** Subscribes to /ws/events (shared connection, automatic reconnect). Returns whether it is connected. */
export function useLiveEvents(onEvent: (e: LiveEvent) => void): boolean {
  const handler = useRef(onEvent);
  handler.current = onEvent;
  const [connected, setConnected] = useState(eventsHub.connected);

  useEffect(() => {
    const listener = (e: LiveEvent) => handler.current(e);
    setConnected(eventsHub.connected);
    return hubSubscribe(listener, setConnected);
  }, []);
  return connected;
}

/** Re-renders every `ms` (for live downtime clocks). */
export function useTick(ms = 30000): number {
  const [t, setT] = useState(() => Date.now());
  useEffect(() => {
    const id = window.setInterval(() => setT(Date.now()), ms);
    return () => window.clearInterval(id);
  }, [ms]);
  return t;
}
