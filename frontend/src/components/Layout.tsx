import {
  BadgeCheck, BarChart3, Bell, BookOpen, Boxes, Building2, CheckCheck, ChevronsLeft, ChevronsRight, ClipboardList, Factory, FileClock,
  LayoutDashboard, LogOut, Menu, Mic, Receipt, ScrollText, Settings2, Users, X, type LucideIcon,
} from "lucide-react";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { ago, inr } from "../lib/format";
import { useApi, useLiveEvents } from "../lib/hooks";
import type { Approval, Factory as FactoryT, Notification, WorkOrder } from "../lib/types";
import { Logo, LogoMark } from "./brand";
import { Avatar, Button, cx, IconButton, StatusDot } from "./ui";

interface NavItem { to: string; label: string; icon: LucideIcon; perm?: string; badge?: "approvals" | "open"; live?: boolean }

const NAV: { label: string; items: NavItem[] }[] = [
  { label: "Operations", items: [
    { to: "/", label: "Overview", icon: LayoutDashboard },
    { to: "/voice", label: "Live Voice Agent", icon: Mic, perm: "voice.use", live: true },
    { to: "/work-orders", label: "Work orders", icon: ClipboardList, perm: "workorder.read", badge: "open" },
    { to: "/approvals", label: "Approvals", icon: BadgeCheck, perm: "approval.read", badge: "approvals" },
  ] },
  { label: "Plant", items: [
    { to: "/assets", label: "Assets & machines", icon: Factory, perm: "asset.read" },
    { to: "/inventory", label: "Spare parts", icon: Boxes, perm: "inventory.read" },
    { to: "/purchase-requests", label: "Purchase requests", icon: Receipt, perm: "purchase.read" },
    { to: "/documents", label: "Manuals & SOPs", icon: BookOpen, perm: "asset.read" },
  ] },
  { label: "Insights", items: [
    { to: "/analytics", label: "Analytics", icon: BarChart3, perm: "analytics.read" },
    { to: "/handovers", label: "Shift handover", icon: FileClock, perm: "handover.read" },
    { to: "/audit", label: "Audit trail", icon: ScrollText, perm: "audit.read" },
  ] },
  { label: "Administration", items: [
    { to: "/users", label: "Users & roles", icon: Users, perm: "admin.manage" },
    { to: "/settings", label: "Settings", icon: Settings2, perm: "admin.manage" },
  ] },
];

const COLLAPSE_KEY = "linesaathi.sidebar";

/** Closes a popover on outside click or Escape. */
function useDismiss(open: boolean, onClose: () => void) {
  const ref = useRef<HTMLDivElement | null>(null);
  useEffect(() => {
    if (!open) return;
    const down = (e: MouseEvent) => { if (ref.current && !ref.current.contains(e.target as Node)) onClose(); };
    const key = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    document.addEventListener("mousedown", down);
    document.addEventListener("keydown", key);
    return () => {
      document.removeEventListener("mousedown", down);
      document.removeEventListener("keydown", key);
    };
  }, [open, onClose]);
  return ref;
}

export function Layout() {
  const { user, logout, can } = useAuth();
  const nav = useNavigate();
  const loc = useLocation();
  const onVoice = loc.pathname === "/voice";
  const [drawer, setDrawer] = useState(false);
  const [collapsed, setCollapsed] = useState(() => localStorage.getItem(COLLAPSE_KEY) === "1");
  const notes = useApi<Notification[]>("/api/notifications");
  const pending = useApi<Approval[]>(can("approval.read") ? "/api/approvals?status=pending" : null);
  const open = useApi<WorkOrder[]>(can("workorder.read") ? "/api/work-orders?open=true" : null);
  const factories = useApi<FactoryT[]>("/api/factories");
  const live = useLiveEvents((e) => {
    if (e.type.startsWith("approval") || e.type.startsWith("inventory")) void notes.reload();
    if (e.type.startsWith("approval") || e.type.startsWith("workorder")) {
      void pending.reload();
      void open.reload();
    }
  });

  useEffect(() => setDrawer(false), [loc.pathname]);
  useEffect(() => localStorage.setItem(COLLAPSE_KEY, collapsed ? "1" : "0"), [collapsed]);
  useEffect(() => {
    const seg = `/${loc.pathname.split("/")[1] ?? ""}`;
    const item = NAV.flatMap((g) => g.items).find((n) => n.to === seg);
    document.title = item && item.to !== "/" ? `${item.label} · LineSaathi` : "LineSaathi";
  }, [loc.pathname]);

  if (!user) return null;
  const counts = {
    approvals: (pending.data ?? []).filter((a) => a.can_decide).length,
    open: (open.data ?? []).length,
  };
  const groups = NAV.map((g) => ({ ...g, items: g.items.filter((n) => !n.perm || can(n.perm)) })).filter((g) => g.items.length);
  const plant = (factories.data ?? []).find((f) => f.id === user.factory_id) ?? factories.data?.[0];
  const signOut = () => { logout(); nav("/login"); };

  const sidebar = (mobile: boolean) => {
    const mini = collapsed && !mobile;
    return (
      <nav aria-label="Main" className="flex h-full flex-col bg-navy-800 text-slate-300">
        <div className={cx("flex h-16 shrink-0 items-center border-b border-white/[0.06]", mini ? "justify-center px-2" : "justify-between px-4")}>
          <Link to="/" className="rounded-lg" aria-label="LineSaathi home">{mini ? <LogoMark className="size-8" /> : <Logo />}</Link>
          {mobile && <IconButton dark label="Close menu" onClick={() => setDrawer(false)}><X className="size-5" /></IconButton>}
        </div>
        <div className={cx("flex-1 space-y-6 overflow-y-auto py-5 scrollbar-thin", mini ? "px-2" : "px-3")}>
          {groups.map((g) => (
            <div key={g.label}>
              {!mini && <p className="mb-1.5 px-3 text-[11px] font-semibold uppercase tracking-[0.08em] text-navy-400">{g.label}</p>}
              {mini && <div className="mx-auto mb-2 h-px w-6 bg-white/[0.08]" aria-hidden />}
              <ul className="space-y-0.5">
                {g.items.map((n) => {
                  const count = n.badge ? counts[n.badge] : 0;
                  return (
                    <li key={n.to}>
                      <NavLink to={n.to} end={n.to === "/"} title={mini ? n.label : undefined}
                        className={({ isActive }) => cx("group relative flex h-9 items-center gap-3 rounded-lg text-[13.5px] transition-colors",
                          mini ? "justify-center" : "px-3",
                          isActive ? "bg-white/[0.08] font-medium text-white" : "text-slate-400 hover:bg-white/[0.04] hover:text-slate-100")}>
                        {({ isActive }) => (
                          <>
                            {isActive && <span className={cx("absolute top-1/2 h-5 w-[3px] -translate-y-1/2 rounded-r-full bg-brand-400", mini ? "-left-2" : "-left-3")} aria-hidden />}
                            <n.icon className={cx("size-[18px] shrink-0", isActive ? "text-brand-300" : n.live ? "text-brand-300/80" : "text-slate-500 group-hover:text-slate-300")} aria-hidden />
                            {!mini && <span className="truncate">{n.label}</span>}
                            {!mini && n.live && (
                              <span className="ml-auto inline-flex items-center gap-1 rounded-full bg-brand-500/15 px-1.5 py-px text-[10px] font-semibold uppercase tracking-wide text-brand-300">
                                <span className="size-1.5 rounded-full bg-brand-400 animate-live" aria-hidden /> Live
                              </span>
                            )}
                            {!mini && count > 0 && (
                              <span className={cx("ml-auto rounded-full px-1.5 text-[11px] font-semibold leading-5 tabular-nums",
                                n.badge === "approvals" ? "bg-warn-400/15 text-warn-300" : "bg-white/[0.08] text-slate-300")}
                                aria-label={n.badge === "approvals" ? `${count} awaiting your decision` : `${count} open`}>{count}</span>
                            )}
                            {mini && count > 0 && <span className={cx("absolute right-1.5 top-1.5 size-2 rounded-full ring-2 ring-navy-800", n.badge === "approvals" ? "bg-warn-400" : "bg-slate-400")} aria-hidden />}
                          </>
                        )}
                      </NavLink>
                    </li>
                  );
                })}
              </ul>
            </div>
          ))}
        </div>
        <div className={cx("shrink-0 border-t border-white/[0.06]", mini ? "space-y-2 p-2" : "p-3")}>
          {!mobile && (
            <button type="button" onClick={() => setCollapsed((c) => !c)} title={mini ? "Expand sidebar" : "Collapse sidebar"}
              className={cx("mb-2 flex h-8 w-full items-center gap-2 rounded-lg text-xs text-slate-500 transition hover:bg-white/[0.04] hover:text-slate-200", mini ? "justify-center" : "px-3")}>
              {mini ? <ChevronsRight className="size-4" /> : <><ChevronsLeft className="size-4" /> Collapse</>}
            </button>
          )}
          <div className={cx("flex items-center gap-3 rounded-lg", !mini && "bg-white/[0.03] p-2 ring-1 ring-inset ring-white/[0.05]")}>
            <Avatar name={user.name} size="md" className={mini ? "mx-auto" : ""} />
            {!mini && (
              <div className="min-w-0 flex-1">
                <p className="truncate text-[13px] font-medium text-white">{user.name}</p>
                <p className="truncate text-[11px] text-navy-300">{user.role_label}</p>
              </div>
            )}
            {!mini && <IconButton dark label="Sign out" onClick={signOut} className="size-8"><LogOut className="size-4" /></IconButton>}
          </div>
        </div>
      </nav>
    );
  };

  return (
    <div className="flex h-full">
      <aside className={cx("hidden shrink-0 transition-[width] duration-200 ease-out lg:block", collapsed ? "w-[72px]" : "w-64")}>{sidebar(false)}</aside>

      {drawer && (
        <div className="fixed inset-0 z-50 flex lg:hidden" role="dialog" aria-modal="true" aria-label="Menu">
          <div className="w-72 max-w-[85vw] shadow-pop animate-slide-in-left">{sidebar(true)}</div>
          <button type="button" className="flex-1 bg-navy-950/50 backdrop-blur-[2px] animate-fade-in" onClick={() => setDrawer(false)} aria-label="Close menu" />
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className={cx("z-20 flex h-14 shrink-0 items-center gap-2 border-b px-3 sm:px-4 lg:h-16 lg:px-6",
          onVoice ? "border-white/[0.06] bg-navy-900 text-white" : "border-slate-200/80 bg-white/90 backdrop-blur")}>
          <IconButton dark={onVoice} label="Open menu" className="lg:hidden" onClick={() => setDrawer(true)}><Menu className="size-5" /></IconButton>
          <Link to="/" className="lg:hidden" aria-label="LineSaathi home"><LogoMark className="size-7" /></Link>
          <div className={cx("hidden min-w-0 items-center gap-2 text-[13px] sm:flex", onVoice ? "text-slate-400" : "text-slate-500")}>
            <Building2 className="size-4 shrink-0" aria-hidden />
            <span className={cx("truncate font-medium", onVoice ? "text-slate-200" : "text-slate-800")}>{user.org_name}</span>
            {plant && <span className="hidden truncate 2xl:inline">· {plant.name}{plant.location ? `, ${plant.location}` : ""}</span>}
            {(factories.data?.length ?? 0) > 1 && <span className="hidden whitespace-nowrap 2xl:inline">· {factories.data!.length} plants</span>}
          </div>

          <div className="ml-auto flex items-center gap-1.5 sm:gap-2">
            <span className={cx("hidden items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium md:inline-flex",
              onVoice ? "bg-white/[0.06] text-slate-300" : "bg-slate-100 text-slate-600")}
              title={live ? "Live updates connected" : "Reconnecting to live updates…"}>
              <StatusDot tone={live ? "green" : "slate"} pulse={live} /> {live ? "Live" : "Reconnecting"}
            </span>
            {counts.open > 0 && (
              <Link to="/work-orders" className={cx("inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ring-inset transition",
                onVoice ? "bg-bad-500/15 text-bad-200 ring-bad-400/30 hover:bg-bad-500/25" : "bg-bad-50 text-bad-700 ring-bad-200 hover:bg-bad-100")}
                title="Open breakdowns on your lines">
                <StatusDot tone="red" pulse /> {counts.open} <span className="hidden sm:inline">{counts.open === 1 ? "machine down" : "machines down"}</span>
              </Link>
            )}
            {can("voice.use") && !onVoice && (
              <Link to="/voice" className="hidden lg:block"><Button variant="primary" size="sm"><Mic className="size-4" /> Report breakdown</Button></Link>
            )}
            <Notifications dark={onVoice} items={notes.data ?? []} onOpenItem={async (n) => {
              await api.post(`/api/notifications/${n.id}/read`).catch(() => undefined);
              void notes.reload();
              nav(n.link);
            }} onReadAll={async () => {
              await Promise.all((notes.data ?? []).filter((n) => !n.read).map((n) => api.post(`/api/notifications/${n.id}/read`).catch(() => undefined)));
              void notes.reload();
            }} />
            <UserMenu dark={onVoice} onSignOut={signOut} />
          </div>
        </header>

        <main id="main" className={cx("min-w-0 flex-1 overflow-y-auto scrollbar-thin", onVoice ? "bg-navy-900" : "pb-24 lg:pb-0")}>
          <Outlet />
        </main>
      </div>

      {!onVoice && <BottomNav onMenu={() => setDrawer(true)} approvals={counts.approvals} />}
    </div>
  );
}

function Notifications({ items, dark, onOpenItem, onReadAll }: { items: Notification[]; dark: boolean; onOpenItem: (n: Notification) => void; onReadAll: () => void }) {
  const [open, setOpen] = useState(false);
  const ref = useDismiss(open, () => setOpen(false));
  const unread = items.filter((n) => !n.read).length;
  return (
    <div className="relative" ref={ref}>
      <IconButton dark={dark} label={unread ? `Notifications, ${unread} unread` : "Notifications"} onClick={() => setOpen((o) => !o)} aria-expanded={open}>
        <Bell className="size-[18px]" />
        {unread > 0 && <span className="absolute right-1 top-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-bad-600 px-1 text-[10px] font-semibold text-white ring-2 ring-white tabular-nums">{unread}</span>}
      </IconButton>
      {open && (
        <div className="absolute right-0 z-40 mt-2 w-[min(24rem,calc(100vw-1.5rem))] overflow-hidden rounded-xl border border-slate-200 bg-white text-slate-800 shadow-pop animate-scale-in">
          <div className="flex items-center justify-between border-b border-slate-100 px-4 py-3">
            <p className="text-sm font-semibold text-slate-900">Notifications</p>
            {unread > 0 && <button type="button" onClick={() => onReadAll()} className="inline-flex items-center gap-1 text-xs font-medium text-brand-700 hover:underline"><CheckCheck className="size-3.5" /> Mark all read</button>}
          </div>
          <div className="max-h-[420px] overflow-y-auto scrollbar-thin">
            {items.length === 0 && <p className="px-4 py-10 text-center text-[13px] text-slate-500">You're all caught up.</p>}
            {items.map((n) => (
              <button key={n.id} type="button" onClick={() => { setOpen(false); onOpenItem(n); }}
                className="flex w-full gap-3 border-b border-slate-50 px-4 py-3 text-left transition hover:bg-slate-50">
                <span className={cx("mt-1.5 size-2 shrink-0 rounded-full", n.read ? "bg-transparent" : n.kind.startsWith("approval.requested") ? "bg-warn-500" : n.kind.includes("rejected") ? "bg-bad-500" : "bg-brand-500")} aria-hidden />
                <span className="min-w-0 flex-1">
                  <span className={cx("block text-[13px] leading-5", n.read ? "text-slate-600" : "font-medium text-slate-900")}>{n.title}</span>
                  <span className="block text-xs leading-5 text-slate-500">{n.body}</span>
                  <span className="mt-0.5 block text-[11px] text-slate-400">{ago(n.created_at)}</span>
                </span>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function UserMenu({ dark, onSignOut }: { dark: boolean; onSignOut: () => void }) {
  const { user } = useAuth();
  const [open, setOpen] = useState(false);
  const ref = useDismiss(open, () => setOpen(false));
  if (!user) return null;
  return (
    <div className="relative" ref={ref}>
      <button type="button" onClick={() => setOpen((o) => !o)} aria-expanded={open} aria-label="Account"
        className={cx("flex items-center gap-2 rounded-full p-0.5 pr-0.5 transition sm:pr-2.5", dark ? "hover:bg-white/10" : "hover:bg-slate-100")}>
        <Avatar name={user.name} size="sm" />
        <span className="hidden whitespace-nowrap text-left leading-tight xl:block">
          <span className={cx("block text-[13px] font-medium", dark ? "text-white" : "text-slate-800")}>{user.name.split(" ")[0]}</span>
          <span className={cx("block text-[11px]", dark ? "text-slate-400" : "text-slate-500")}>{user.role_label}</span>
        </span>
      </button>
      {open && (
        <div className="absolute right-0 z-40 mt-2 w-64 overflow-hidden rounded-xl border border-slate-200 bg-white text-slate-800 shadow-pop animate-scale-in">
          <div className="flex items-center gap-3 border-b border-slate-100 p-4">
            <Avatar name={user.name} size="lg" />
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold text-slate-900">{user.name}</p>
              <p className="truncate text-xs text-slate-500">{user.email}</p>
            </div>
          </div>
          <dl className="space-y-1.5 px-4 py-3 text-xs">
            <div className="flex justify-between gap-2"><dt className="text-slate-500">Role</dt><dd className="font-medium text-slate-800">{user.role_label}</dd></div>
            <div className="flex justify-between gap-2"><dt className="text-slate-500">Organisation</dt><dd className="truncate font-medium text-slate-800">{user.org_name}</dd></div>
            {user.approval_limit != null && <div className="flex justify-between gap-2"><dt className="text-slate-500">Approval limit</dt><dd className="font-medium text-slate-800">{inr(user.approval_limit)}</dd></div>}
          </dl>
          <div className="border-t border-slate-100 p-2">
            <button type="button" onClick={onSignOut} className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-[13px] text-slate-700 hover:bg-slate-50">
              <LogOut className="size-4 text-slate-500" /> Sign out
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

function BottomNav({ onMenu, approvals }: { onMenu: () => void; approvals: number }) {
  const { can } = useAuth();
  const item = (to: string, label: string, Icon: LucideIcon, badge = 0) => (
    <NavLink to={to} end={to === "/"} className={({ isActive }) => cx("relative flex flex-col items-center justify-center gap-0.5 py-2 text-[11px] font-medium",
      isActive ? "text-brand-700" : "text-slate-500")}>
      <Icon className="size-5" aria-hidden />
      {label}
      {badge > 0 && <span className="absolute right-[calc(50%-18px)] top-1 rounded-full bg-warn-500 px-1 text-[10px] font-semibold leading-4 text-white tabular-nums">{badge}</span>}
    </NavLink>
  );
  return (
    <nav aria-label="Quick" className="fixed inset-x-0 bottom-0 z-30 border-t border-slate-200 bg-white/95 pb-[env(safe-area-inset-bottom)] backdrop-blur lg:hidden">
      <div className="mx-auto grid max-w-lg grid-cols-5 items-end">
        {item("/", "Home", LayoutDashboard)}
        {can("workorder.read") ? item("/work-orders", "Orders", ClipboardList) : <span />}
        {can("voice.use") ? (
          <Link to="/voice" className="flex flex-col items-center pb-1.5 text-[11px] font-medium text-slate-600" aria-label="Report a breakdown by voice">
            <span className="-mt-5 mb-0.5 flex size-14 items-center justify-center rounded-full bg-brand-600 text-white shadow-glow ring-4 ring-white">
              <Mic className="size-6" aria-hidden />
            </span>
            Report
          </Link>
        ) : <span />}
        {can("approval.read") ? item("/approvals", "Approvals", BadgeCheck, approvals) : can("inventory.read") ? item("/inventory", "Spares", Boxes) : <span />}
        <button type="button" onClick={onMenu} className="flex flex-col items-center justify-center gap-0.5 py-2 text-[11px] font-medium text-slate-500">
          <Menu className="size-5" aria-hidden /> More
        </button>
      </div>
    </nav>
  );
}

export function Page({ children, wide, className }: { children: ReactNode; wide?: boolean; className?: string }) {
  return <div className={cx("mx-auto w-full px-4 py-6 animate-fade-in sm:px-6 lg:px-8 lg:py-8", wide ? "max-w-[1600px]" : "max-w-[1400px]", className)}>{children}</div>;
}
