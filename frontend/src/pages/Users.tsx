import { Plus } from "lucide-react";
import { useState } from "react";
import { Page } from "../components/Layout";
import { Badge, Button, Card, ErrorBox, Field, inputCls, Loading, Modal, PageHeader, Table, Toast } from "../components/ui";
import { api, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { inr, LANGS } from "../lib/format";
import { useApi } from "../lib/hooks";
import type { Line, OrgUser, Role } from "../lib/types";

const ROLES: { v: Role; l: string }[] = [
  { v: "technician", l: "Technician" }, { v: "supervisor", l: "Supervisor" }, { v: "maintenance_head", l: "Maintenance Head" }, { v: "plant_admin", l: "Plant Administrator" },
];

export function Users() {
  const { user: me } = useAuth();
  const users = useApi<OrgUser[]>("/api/users");
  const lines = useApi<Line[]>("/api/lines");
  const [edit, setEdit] = useState<OrgUser | "new" | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const lineName = (id: string) => lines.data?.find((l) => l.id === id)?.name ?? id;
  return (
    <Page>
      <PageHeader title="Users & roles" subtitle="Roles decide what each person can do; limits decide what they can approve"
        actions={<Button variant="primary" onClick={() => setEdit("new")}><Plus className="size-4" /> Add user</Button>} />
      <Card padded={false}>
        {users.error && <div className="p-4"><ErrorBox message={users.error} /></div>}
        {users.loading && !users.data ? <Loading /> : (
          <Table head={["Name", "Role", "Lines", "Language", "Approval limit", "Status", ""]}>
            {(users.data ?? []).map((u) => (
              <tr key={u.id} className="hover:bg-slate-50">
                <td className="px-4 py-2.5"><p className="font-medium">{u.name}</p><p className="text-xs text-slate-500">{u.email}</p></td>
                <td className="px-4 py-2.5"><Badge tone={u.role === "plant_admin" ? "violet" : u.role === "maintenance_head" ? "blue" : u.role === "supervisor" ? "amber" : "slate"}>{u.role_label}</Badge></td>
                <td className="px-4 py-2.5 text-slate-600">{u.line_ids.length ? u.line_ids.map(lineName).join(", ") : "All"}</td>
                <td className="px-4 py-2.5 text-slate-600">{u.preferred_language}</td>
                <td className="px-4 py-2.5 tabular">{inr(u.effective_limit)} {u.approval_limit === null && <span className="text-xs text-slate-400">(role default)</span>}</td>
                <td className="px-4 py-2.5"><Badge tone={u.active ? "green" : "slate"}>{u.active ? "active" : "inactive"}</Badge></td>
                <td className="px-4 py-2.5 text-right"><Button size="sm" variant="ghost" onClick={() => setEdit(u)} disabled={u.id === me?.id}>Edit</Button></td>
              </tr>
            ))}
          </Table>
        )}
      </Card>
      {edit && <UserForm u={edit === "new" ? null : edit} lines={lines.data ?? []} onClose={() => setEdit(null)} onDone={(m) => { setToast(m); void users.reload(); }} />}
      {toast && <Toast message={toast} onClose={() => setToast(null)} />}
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
        onDone(`${f.name} created`);
      }
      onClose();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };
  return (
    <Modal open onClose={onClose} title={u ? `Edit ${u.name}` : "Add user"} wide footer={<><Button onClick={onClose}>Cancel</Button><Button variant="primary" loading={busy} onClick={submit}>Save</Button></>}>
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Name"><input className={inputCls} value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} /></Field>
        <Field label="Email"><input className={inputCls} value={f.email} disabled={!!u} onChange={(e) => setF({ ...f, email: e.target.value })} /></Field>
        <Field label="Role"><select className={inputCls} value={f.role} onChange={(e) => setF({ ...f, role: e.target.value as Role })}>{ROLES.map((r) => <option key={r.v} value={r.v}>{r.l}</option>)}</select></Field>
        {!u && <Field label="Initial password" hint="At least 8 characters"><input type="password" className={inputCls} value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} /></Field>}
        <Field label="Preferred language"><select className={inputCls} value={f.preferred_language} onChange={(e) => setF({ ...f, preferred_language: e.target.value })}>{LANGS.map((l) => <option key={l.code} value={l.code}>{l.label}</option>)}</select></Field>
        <Field label="Personal approval limit (₹)" hint="Leave empty to use the role default"><input type="number" min={0} className={inputCls} value={f.limit} onChange={(e) => setF({ ...f, limit: e.target.value })} /></Field>
        <div className="sm:col-span-2">
          <p className="mb-1 text-xs font-medium text-slate-700">Lines (none = all lines)</p>
          <div className="flex flex-wrap gap-2">
            {lines.map((l) => (
              <label key={l.id} className="flex items-center gap-1.5 rounded-lg bg-slate-50 px-2.5 py-1.5 text-sm">
                <input type="checkbox" checked={f.line_ids.includes(l.id)} onChange={(e) => setF({ ...f, line_ids: e.target.checked ? [...f.line_ids, l.id] : f.line_ids.filter((x) => x !== l.id) })} /> {l.name}
              </label>
            ))}
          </div>
        </div>
        {u && <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={f.active} onChange={(e) => setF({ ...f, active: e.target.checked })} /> Active</label>}
      </div>
      {err && <div className="mt-4"><ErrorBox message={err} /></div>}
    </Modal>
  );
}
