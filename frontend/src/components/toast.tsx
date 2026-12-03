import { AlertTriangle, CheckCircle2, Info, X } from "lucide-react";
import { createContext, useCallback, useContext, useMemo, useRef, useState, type ReactNode } from "react";
import { cx } from "./ui";

type ToastTone = "green" | "red" | "blue";
interface ToastItem { id: number; message: string; tone: ToastTone }
interface ToastApi { push: (message: string, tone?: ToastTone) => void }

const Ctx = createContext<ToastApi | null>(null);

/** App-wide toasts: one stack, auto-dismissed, announced politely to screen readers. */
export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<ToastItem[]>([]);
  const seq = useRef(0);
  const dismiss = useCallback((id: number) => setItems((x) => x.filter((t) => t.id !== id)), []);
  const push = useCallback((message: string, tone: ToastTone = "green") => {
    const id = ++seq.current;
    setItems((x) => [...x.slice(-2), { id, message, tone }]);
    window.setTimeout(() => dismiss(id), 5000);
  }, [dismiss]);
  const api = useMemo(() => ({ push }), [push]);
  return (
    <Ctx.Provider value={api}>
      {children}
      <div aria-live="polite" className="pointer-events-none fixed inset-x-0 bottom-24 z-[70] flex flex-col items-center gap-2 px-4 sm:inset-x-auto sm:bottom-6 sm:right-6 sm:items-end">
        {items.map((t) => (
          <div key={t.id} role="status"
            className="pointer-events-auto flex w-full max-w-sm items-start gap-3 rounded-xl bg-navy-900 px-4 py-3 text-sm text-white shadow-pop ring-1 ring-white/10 animate-toast-in">
            {t.tone === "green" ? <CheckCircle2 className="mt-0.5 size-4 shrink-0 text-ok-400" aria-hidden />
              : t.tone === "red" ? <AlertTriangle className="mt-0.5 size-4 shrink-0 text-bad-400" aria-hidden />
              : <Info className="mt-0.5 size-4 shrink-0 text-brand-400" aria-hidden />}
            <p className="min-w-0 flex-1 leading-5">{t.message}</p>
            <button type="button" onClick={() => dismiss(t.id)} aria-label="Dismiss"
              className={cx("-mr-1 flex size-6 shrink-0 items-center justify-center rounded-md text-slate-400 hover:bg-white/10 hover:text-white")}>
              <X className="size-3.5" />
            </button>
          </div>
        ))}
      </div>
    </Ctx.Provider>
  );
}

export function useToast(): ToastApi {
  const c = useContext(Ctx);
  if (!c) throw new Error("useToast outside ToastProvider");
  return c;
}
