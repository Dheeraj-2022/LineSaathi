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
  const data = text ? (JSON.parse(text) as unknown) : null;
  if (!res.ok) {
    const d = (data ?? {}) as { error?: string; message?: string; detail?: unknown; details?: Record<string, unknown> };
    if (res.status === 401 && path !== "/api/auth/login") {
      tokenStore.clear();
      window.dispatchEvent(new Event("linesaathi:logout"));
    }
    let msg = d.message ?? `Request failed (${res.status})`;
    if (Array.isArray(d.detail)) {
      msg = (d.detail as { loc: string[]; msg: string }[]).map((e) => `${e.loc.slice(1).join(".")}: ${e.msg}`).join("; ");
    }
    throw new ApiError(res.status, d.error ?? "error", msg, d.details ?? {});
  }
  return data as T;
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
