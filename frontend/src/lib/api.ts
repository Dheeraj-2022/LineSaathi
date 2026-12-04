const TOKEN_KEY = "linesaathi.token";

export class ApiError extends Error {
  status: number;
  code: string;
  details: Record<string, unknown>;
  constructor(status: number, code: string, message: string, details: Record<string, unknown> = {}) {
    super(message);
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (t: string) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

function newKey(): string {
  return crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

async function request<T>(method: string, path: string, body?: unknown, opts: { idempotent?: boolean; form?: FormData } = {}): Promise<T> {
  const headers: Record<string, string> = {};
  const token = tokenStore.get();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined && !opts.form) headers["Content-Type"] = "application/json";
  if (opts.idempotent) headers["Idempotency-Key"] = newKey();
  let res: Response;
  try {
    res = await fetch(path, { method, headers, body: opts.form ?? (body !== undefined ? JSON.stringify(body) : undefined) });
  } catch {
    throw new ApiError(0, "network", "Cannot reach the LineSaathi server. Check the connection and try again.");
  }
  const text = await res.text();
  // A proxy, load balancer or crashed handler can answer with plain text or HTML: never surface a JSON parse error.
  let data: unknown = null;
  let isJson = !text;
  if (text) {
    try {
      data = JSON.parse(text);
      isJson = true;
    } catch {
      /* not JSON */
    }
  }
  if (!res.ok) {
    const d = (data ?? {}) as { error?: string; message?: string; detail?: unknown; details?: Record<string, unknown> };
    if (res.status === 401 && path !== "/api/auth/login") {
      tokenStore.clear();
      window.dispatchEvent(new Event("linesaathi:logout"));
    }
    let msg = d.message ?? (typeof d.detail === "string" ? d.detail : statusMessage(res.status));
    if (Array.isArray(d.detail)) {
      msg = (d.detail as { loc: string[]; msg: string }[]).map((e) => `${e.loc.slice(1).join(".")}: ${e.msg}`).join("; ");
    }
    throw new ApiError(res.status, d.error ?? "error", msg, d.details ?? {});
  }
  if (!isJson) throw new ApiError(res.status, "bad_response", "The server sent an unexpected response. Reload the page and try again.");
  return data as T;
}

export function statusMessage(status: number): string {
  if (status === 502 || status === 503 || status === 504) return "The server is temporarily unavailable. Try again in a moment.";
  if (status >= 500) return `The server hit an unexpected error (${status}). Try again; if it keeps happening, tell your admin.`;
  if (status === 404) return "Not found.";
  if (status === 403) return "You do not have permission to do this.";
  return `Request failed (${status})`;
}

export const api = {
  get: <T>(path: string) => request<T>("GET", path),
  post: <T>(path: string, body?: unknown, idempotent = false) => request<T>("POST", path, body ?? {}, { idempotent }),
  patch: <T>(path: string, body: unknown) => request<T>("PATCH", path, body),
  upload: <T>(path: string, file: File, fields: Record<string, string> = {}) => {
    const form = new FormData();
    form.append("file", file);
    for (const [k, v] of Object.entries(fields)) form.append(k, v);
    return request<T>("POST", path, undefined, { form });
  },
};

export function wsUrl(path: string): string {
  const proto = location.protocol === "https:" ? "wss" : "ws";
  return `${proto}://${location.host}${path}?token=${encodeURIComponent(tokenStore.get() ?? "")}`;
}
