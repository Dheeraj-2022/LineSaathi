import { Plus, UserCog, Users as UsersIcon } from "lucide-react";
import { useState } from "react";
import { Page } from "../components/Layout";
import { useToast } from "../components/toast";
import { Avatar, Badge, Button, Card, cx, Empty, ErrorBox, Field, inputCls, Modal, PageHeader, PageSkeleton, SearchInput, Segmented, Table, type Tone } from "../components/ui";
import { api, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { inr, LANGS } from "../lib/format";
import { useApi } from "../lib/hooks";
import type { Line, OrgUser, Role } from "../lib/types";

const ROLES: { v: Role; l: string; tone: Tone; hint: string }[] = [
  { v: "technician", l: "Technician", tone: "slate", hint: "Reports breakdowns by voice, confirms read-backs, records restarts" },
  { v: "supervisor", l: "Supervisor", tone: "blue", hint: "Approves within their limit, handles stock and handovers" },
  { v: "maintenance_head", l: "Maintenance Head", tone: "indigo", hint: "Approves larger spend, sees analytics across lines" },
  { v: "plant_admin", l: "Plant Administrator", tone: "violet", hint: "Manages users, machines, documents and integrations" },
];
const roleOf = (r: Role) => ROLES.find((x) => x.v === r)!;

export function Users() {
  const { user: me } = useAuth();
  const toast = useToast();
  const users = useApi<OrgUser[]>("/api/users");
  const lines = useApi<Line[]>("/api/lines");
  const [edit, setEdit] = useState<OrgUser | "new" | null>(null);
  const [q, setQ] = useState("");
  const [role, setRole] = useState<Role | "all">("all");
  const lineName = (id: string) => lines.data?.find((l) => l.id === id)?.name ?? id;
  const all = users.data ?? [];
  const rows = all.filter((u) => (role === "all" || u.role === role) && (!q || `${u.name} ${u.email}`.toLowerCase().includes(q.toLowerCase())));
  const langLabel = (c: string) => LANGS.find((l) => l.code === c)?.label.split(" ").pop() ?? c;

  return (
    <Page wide>
      <PageHeader title="Users & roles" subtitle="Roles decide what each person can do. Approval limits decide how much they can authorise, and the write gate enforces both."
        actions={<Button variant="primary" onClick={() => setEdit("new")}><Plus className="size-4" /> Add user</Button>} />
      <div className="mb-4 flex flex-col gap-3 lg:flex-row lg:items-center">
        <Segmented label="Role" value={role} onChange={setRole} options={[
          { value: "all", label: "Everyone", count: all.length },
          ...ROLES.map((r) => ({ value: r.v, label: r.l, count: all.filter((u) => u.role === r.v).length })),
        ]} />
        <SearchInput value={q} onChange={setQ} placeholder="Search name or email…" className="w-full lg:ml-auto lg:w-72" />
      </div>
      {users.error && <div className="mb-4"><ErrorBox message={users.error} onRetry={users.reload} /></div>}
      {users.loading && !users.data ? <PageSkeleton stats={0} rows={8} /> : rows.length === 0 ? (
        <Card><Empty icon={<UsersIcon />} title="No users match" /></Card>
      ) : (
        <Card padded={false}>
          <Table head={["Person", "Role", "Lines", "Language", "Approval limit", "Status", ""]}>
            {rows.map((u) => (
              <tr key={u.id} className={cx("transition hover:bg-slate-50/80", !u.active && "opacity-60")}>
                <td className="px-4 py-3">
                  <div className="flex items-center gap-3">
                    <Avatar name={u.name} />
                    <div className="min-w-0"><p className="text-[13px] font-medium text-slate-900">{u.name}{u.id === me?.id && <span className="ml-1.5 text-xs font-normal text-slate-500">(you)</span>}</p><p className="truncate text-xs text-slate-500">{u.email}</p></div>
                  </div>
                </td>
                <td className="px-4 py-3"><Badge tone={roleOf(u.role)?.tone ?? "slate"}>{u.role_label}</Badge></td>
                <td className="max-w-[14rem] px-4 py-3 text-[13px] text-slate-600">{u.line_ids.length ? u.line_ids.map(lineName).join(", ") : "All lines"}</td>
                <td className="px-4 py-3 text-[13px] text-slate-600">{langLabel(u.preferred_language)}</td>
                <td className="whitespace-nowrap px-4 py-3 text-[13px] text-slate-800 tabular-nums">{u.effective_limit ? inr(u.effective_limit) : "None"}{u.approval_limit === null && <span className="block text-xs text-slate-500">Role default</span>}</td>
                <td className="px-4 py-3"><Badge dot tone={u.active ? "green" : "slate"}>{u.active ? "Active" : "Inactive"}</Badge></td>
                <td className="px-4 py-3 text-right">
                  <Button size="sm" variant="ghost" onClick={() => setEdit(u)} disabled={u.id === me?.id} title={u.id === me?.id ? "Another administrator must change your own role or limit" : undefined}>Edit</Button>
                </td>
              </tr>
            ))}
          </Table>
        </Card>
      )}
      {edit && <UserForm u={edit === "new" ? null : edit} lines={lines.data ?? []} onClose={() => setEdit(null)} onDone={(m) => { toast.push(m, "green"); void users.reload(); }} />}
    </Page>
  );
}

function UserForm({ u, lines, onClose, onDone }: { u: OrgUser | null; lines: Line[]; onClose: () => void; onDone: (m: string) => void }) {
  const [f, setF] = useState({
    name: u?.name ?? "", email: u?.email ?? "", role: (u?.role ?? "technician") as Role, password: "", line_ids: u?.line_ids ?? [],
    preferred_language: u?.preferred_language ?? "hi", limit: u?.approval_limit != null ? String(u.approval_limit) : "", active: u?.active ?? true,
  });
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const submit = async () => {
    setBusy(true);
    setErr(null);
    try {
      const limit = f.limit === "" ? null : Number(f.limit);
      if (u) {
        await api.patch(`/api/users/${u.id}`, { name: f.name, role: f.role, line_ids: f.line_ids, preferred_language: f.preferred_language, active: f.active,
          ...(limit === null ? { clear_approval_limit: true } : { approval_limit: limit }) });
        onDone(`${f.name} updated`);
      } else {
        await api.post("/api/users", { name: f.name, email: f.email, role: f.role, password: f.password, line_ids: f.line_ids, preferred_language: f.preferred_language, approval_limit: limit });
        onDone(`${f.name} added`);
      }
      onClose();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };
  return (
    <Modal open onClose={onClose} title={u ? `Edit ${u.name}` : "Add a user"} icon={<UserCog className="size-4" />} wide
      description="Role and limit changes are recorded in the audit trail."
      footer={<><Button onClick={onClose}>Cancel</Button><Button variant="primary" loading={busy} onClick={submit}>{u ? "Save changes" : "Add user"}</Button></>}>
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Name"><input className={inputCls} value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} /></Field>
        <Field label="Email"><input type="email" className={inputCls} value={f.email} disabled={!!u} onChange={(e) => setF({ ...f, email: e.target.value })} /></Field>
        <div className="sm:col-span-2">
          <p className="mb-1.5 text-[13px] font-medium text-slate-700">Role</p>
          <div className="grid gap-2 sm:grid-cols-2" role="radiogroup" aria-label="Role">
            {ROLES.map((r) => (
              <button key={r.v} type="button" role="radio" aria-checked={f.role === r.v} onClick={() => setF({ ...f, role: r.v })}
                className={cx("rounded-lg p-3 text-left ring-1 ring-inset transition", f.role === r.v ? "bg-brand-50/70 ring-2 ring-brand-500" : "ring-slate-200 hover:bg-slate-50")}>
                <span className="block text-[13px] font-medium text-slate-900">{r.l}</span>
                <span className="block text-xs leading-5 text-slate-500">{r.hint}</span>
              </button>
            ))}
          </div>
        </div>
        {!u && <Field label="Initial password" hint="At least 8 characters. Share it privately."><input type="password" autoComplete="new-password" className={inputCls} value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} /></Field>}
        <Field label="Preferred language" hint="Used for voice, read-backs and handovers"><select className={inputCls} value={f.preferred_language} onChange={(e) => setF({ ...f, preferred_language: e.target.value })}>{LANGS.map((l) => <option key={l.code} value={l.code}>{l.label}</option>)}</select></Field>
        <Field label="Personal approval limit (₹)" hint="Leave empty to use the role default"><input type="number" min={0} className={inputCls} value={f.limit} onChange={(e) => setF({ ...f, limit: e.target.value })} /></Field>
        <div className="sm:col-span-2">
          <p className="mb-1.5 text-[13px] font-medium text-slate-700">Lines <span className="font-normal text-slate-500">(none selected means all lines)</span></p>
          <div className="flex flex-wrap gap-2">
            {lines.map((l) => {
              const on = f.line_ids.includes(l.id);
              return (
                <label key={l.id} className={cx("flex cursor-pointer items-center gap-2 rounded-lg px-3 py-1.5 text-[13px] ring-1 ring-inset transition", on ? "bg-brand-50 text-brand-800 ring-brand-300" : "text-slate-700 ring-slate-200 hover:bg-slate-50")}>
                  <input type="checkbox" className="accent-brand-600" checked={on} onChange={(e) => setF({ ...f, line_ids: e.target.checked ? [...f.line_ids, l.id] : f.line_ids.filter((x) => x !== l.id) })} /> {l.name}
                </label>
              );
            })}
          </div>
        </div>
        {u && <label className="flex items-center gap-2 text-sm text-slate-700"><input type="checkbox" className="accent-brand-600" checked={f.active} onChange={(e) => setF({ ...f, active: e.target.checked })} /> Active. Inactive users cannot sign in.</label>}
      </div>
      {err && <div className="mt-4"><ErrorBox message={err} /></div>}
    </Modal>
  );
}
