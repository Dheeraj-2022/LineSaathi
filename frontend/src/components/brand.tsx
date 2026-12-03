import { useId } from "react";
import { cx } from "./ui";

/** The LineSaathi mark: a signal trace (voice → machine pulse) on deep navy. */
export function LogoMark({ className }: { className?: string }) {
  const id = useId().replace(/:/g, "");
  return (
    <svg viewBox="0 0 64 64" className={cx("shrink-0", className)} aria-hidden>
      <defs>
        <linearGradient id={`${id}-bg`} x1="0" y1="0" x2="64" y2="64" gradientUnits="userSpaceOnUse">
          <stop offset="0" stopColor="#1f2f59" />
          <stop offset="1" stopColor="#0a1328" />
        </linearGradient>
        <linearGradient id={`${id}-wave`} x1="12" y1="0" x2="52" y2="0" gradientUnits="userSpaceOnUse">
          <stop offset="0" stopColor="#60a5fa" />
          <stop offset="1" stopColor="#a5b4fc" />
        </linearGradient>
      </defs>
      <rect width="64" height="64" rx="15" fill={`url(#${id}-bg)`} />
      <rect x="0.5" y="0.5" width="63" height="63" rx="14.5" fill="none" stroke="#fff" strokeOpacity="0.1" />
      <path d="M12 34h7l4-11 6 20 5-16 3.5 7H52" fill="none" stroke={`url(#${id}-wave)`} strokeWidth="4.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function Logo({ collapsed, dark = true, subtitle = "Maintenance agent" }: { collapsed?: boolean; dark?: boolean; subtitle?: string }) {
  return (
    <div className="flex min-w-0 items-center gap-2.5">
      <LogoMark className="size-8" />
      {!collapsed && (
        <div className="min-w-0 leading-tight">
          <p className={cx("truncate text-[15px] font-semibold tracking-tight", dark ? "text-white" : "text-slate-900")}>LineSaathi</p>
          <p className={cx("truncate text-[11px]", dark ? "text-navy-300" : "text-slate-500")}>{subtitle}</p>
        </div>
      )}
    </div>
  );
}
