import { Activity, BarChart3, Bell, BookOpen, Boxes, CheckSquare, ClipboardList, Cog, Factory, FileClock, LayoutDashboard, LogOut, Menu, Mic, Receipt, ScrollText, Users, X } from "lucide-react";
import { useState, type ReactNode } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { ago } from "../lib/format";
import { useApi, useLiveEvents } from "../lib/hooks";
import type { Notification } from "../lib/types";
import { cx } from "./ui";

interface NavItem { to: string; label: string; icon: ReactNode; perm?: string; roles?: string[] }

const NAV: NavItem[] = [
  { to: "/", label: "Dashboard", icon: <LayoutDashboard className="size-4" /> },
  { to: "/voice", label: "Report breakdown", icon: <Mic className="size-4" />, perm: "voice.use" },
  { to: "/approvals", label: "Approvals", icon: <CheckSquare className="size-4" />, perm: "approval.read" },
  { to: "/work-orders", label: "Work orders", icon: <ClipboardList className="size-4" />, perm: "workorder.read" },
  { to: "/assets", label: "Assets", icon: <Factory className="size-4" />, perm: "asset.read" },
  { to: "/documents", label: "Manuals & SOPs", icon: <BookOpen className="size-4" />, perm: "asset.read" },
  { to: "/inventory", label: "Inventory", icon: <Boxes className="size-4" />, perm: "inventory.read" },
  { to: "/purchase-requests", label: "Purchase requests", icon: <Receipt className="size-4" />, perm: "purchase.read" },
  { to: "/analytics", label: "Analytics", icon: <BarChart3 className="size-4" />, perm: "analytics.read" },
  { to: "/handovers", label: "Shift handover", icon: <FileClock className="size-4" />, perm: "handover.read" },
  { to: "/audit", label: "Audit trail", icon: <ScrollText className="size-4" />, perm: "audit.read" },
  { to: "/users", label: "Users & roles", icon: <Users className="size-4" />, perm: "admin.manage" },
  { to: "/settings", label: "Organisation", icon: <Cog className="size-4" />, perm: "admin.manage" },
];

export function Layout() {
  const { user, logout, can } = useAuth();
  const nav = useNavigate();
  const [open, setOpen] = useState(false);
  const [bell, setBell] = useState(false);
  const notes = useApi<Notification[]>("/api/notifications");
  const live = useLiveEvents((e) => {
    if (e.type.startsWith("approval") || e.type.startsWith("inventory")) void notes.reload();
  });
  if (!user) return null;
  const unread = (notes.data ?? []).filter((n) => !n.read).length;
  const items = NAV.filter((n) => !n.perm || can(n.perm));

  const sidebar = (
    <nav className="flex h-full flex-col bg-ink-950 text-slate-300">
      <div className="flex items-center gap-2.5 px-5 py-5">
        <img src="/icon.svg" alt="" className="size-8" />
        <div>
          <p className="text-[15px] font-semibold tracking-tight text-white">LineSaathi</p>
          <p className="text-[11px] text-slate-500">Maintenance co-pilot</p>
        </div>
      </div>
      <div className="flex-1 space-y-0.5 overflow-y-auto px-3 scrollbar-thin">
        {items.map((n) => (
          <NavLink key={n.to} to={n.to} end={n.to === "/"} onClick={() => setOpen(false)}
            className={({ isActive }) => cx("flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition",
              isActive ? "bg-white/10 font-medium text-white" : "hover:bg-white/5 hover:text-white")}>
            {n.icon}
            {n.label}
            {n.to === "/voice" && <span className="ml-auto size-1.5 rounded-full bg-brand-500" />}
          </NavLink>
        ))}
      </div>
      <div className="border-t border-white/10 p-4">
        <p className="truncate text-sm font-medium text-white">{user.name}</p>
        <p className="truncate text-xs text-slate-500">{user.role_label} · {user.org_name}</p>
        <button onClick={() => { logout(); nav("/login"); }} className="mt-3 flex items-center gap-2 text-xs text-slate-400 hover:text-white">
          <LogOut className="size-3.5" /> Sign out
        </button>
      </div>
    </nav>
  );

  return (
    <div className="flex h-full">
      <aside className="hidden w-60 shrink-0 lg:block">{sidebar}</aside>
      {open && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div className="w-64">{sidebar}</div>
          <button className="flex-1 bg-black/40" onClick={() => setOpen(false)} aria-label="Close menu" />
        </div>
      )}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 shrink-0 items-center gap-3 border-b border-slate-200 bg-white px-4 lg:px-8">
          <button className="rounded p-1.5 text-slate-600 hover:bg-slate-100 lg:hidden" onClick={() => setOpen(true)} aria-label="Open menu">
            {open ? <X className="size-5" /> : <Menu className="size-5" />}
          </button>
          <p className="truncate text-sm text-slate-500">{user.org_name}</p>
          <div className="ml-auto flex items-center gap-3">
            <span className="hidden items-center gap-1.5 text-xs text-slate-500 sm:flex" title={live ? "Live updates connected" : "Reconnecting…"}>
              <Activity className={cx("size-3.5", live ? "text-emerald-500" : "text-slate-300")} /> {live ? "Live" : "Offline"}
            </span>
            <div className="relative">
              <button onClick={() => setBell((b) => !b)} className="relative rounded-lg p-2 text-slate-600 hover:bg-slate-100" aria-label="Notifications">
                <Bell className="size-4.5" />
                {unread > 0 && <span className="absolute right-1 top-1 flex size-4 items-center justify-center rounded-full bg-rose-600 text-[10px] font-semibold text-white">{unread}</span>}
              </button>
              {bell && (
                <div className="absolute right-0 z-30 mt-2 w-80 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-lg">
                  <p className="border-b border-slate-100 px-4 py-2.5 text-xs font-semibold text-slate-700">Notifications</p>
                  <div className="max-h-96 overflow-y-auto scrollbar-thin">
                    {(notes.data ?? []).length === 0 && <p className="px-4 py-6 text-center text-xs text-slate-500">You're all caught up.</p>}
                    {(notes.data ?? []).map((n) => (
                      <button key={n.id} className={cx("block w-full border-b border-slate-50 px-4 py-3 text-left hover:bg-slate-50", !n.read && "bg-amber-50/40")}
                        onClick={async () => { setBell(false); await api.post(`/api/notifications/${n.id}/read`); void notes.reload(); nav(n.link); }}>
                        <p className="text-sm font-medium text-slate-800">{n.title}</p>
                        <p className="text-xs text-slate-500">{n.body}</p>
                        <p className="mt-1 text-[11px] text-slate-400">{ago(n.created_at)}</p>
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        </header>
        <main className="min-w-0 flex-1 overflow-y-auto scrollbar-thin">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

export function Page({ children, wide }: { children: ReactNode; wide?: boolean }) {
  return <div className={cx("mx-auto px-4 py-6 lg:px-8", wide ? "max-w-[1500px]" : "max-w-7xl")}>{children}</div>;
}
