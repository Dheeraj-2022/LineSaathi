import { ShieldCheck, ShieldX } from "lucide-react";
import { Fragment, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Page } from "../components/Layout";
import { Badge, Button, Card, Empty, ErrorBox, Loading, PageHeader, Table } from "../components/ui";
import { api, ApiError } from "../lib/api";
import { dateTime } from "../lib/format";
import { useApi, useLiveEvents } from "../lib/hooks";
import type { AuditEvent } from "../lib/types";

export function Audit() {
  const [params] = useSearchParams();
  const wo = params.get("work_order_id");
  const list = useApi<AuditEvent[]>(`/api/audit?limit=500${wo ? `&work_order_id=${wo}` : ""}`);
  useLiveEvents(() => void list.reload());
  const [verify, setVerify] = useState<{ valid: boolean; checked: number; error?: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  const check = async () => {
    setBusy(true);
    setErr(null);
    try {
      setVerify(await api.get("/api/audit/verify"));
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };
  return (
    <Page>
      <PageHeader title="Audit trail" subtitle={wo ? "Events for one work order" : "Append-only, hash-chained record of every action"}
        actions={<Button onClick={check} loading={busy}><ShieldCheck className="size-4" /> Verify integrity</Button>} />
      {err && <div className="mb-4"><ErrorBox message={err} /></div>}
      {verify && (
        <div className={`mb-4 flex items-center gap-2 rounded-lg p-3 text-sm ${verify.valid ? "bg-emerald-50 text-emerald-800" : "bg-rose-50 text-rose-800"}`}>
          {verify.valid ? <ShieldCheck className="size-4" /> : <ShieldX className="size-4" />}
          {verify.valid ? `Chain intact: ${verify.checked} events verified, no gaps or modifications.` : `Integrity failure: ${verify.error}`}
        </div>
      )}
      <Card padded={false}>
        {list.error && <div className="p-4"><ErrorBox message={list.error} /></div>}
        {list.loading && !list.data ? <Loading /> : (
          <Table head={["#", "Time", "Actor", "Action", "Summary", "Work order"]} empty={list.data?.length === 0 && <Empty title="No events" />}>
            {(list.data ?? []).map((e) => (
              <Fragment key={e.id}>
                <tr className="cursor-pointer hover:bg-slate-50" onClick={() => setOpen(open === e.id ? null : e.id)}>
                  <td className="px-4 py-2 text-xs text-slate-400 tabular">{e.seq}</td>
                  <td className="whitespace-nowrap px-4 py-2 text-xs text-slate-500">{dateTime(e.at)}</td>
                  <td className="whitespace-nowrap px-4 py-2">{e.actor_name}<span className="block text-xs text-slate-400">{e.actor_role.replace("_", " ")}</span></td>
                  <td className="px-4 py-2"><Badge tone={e.action.includes("approved") ? "green" : e.action.includes("reject") || e.action.includes("fail") ? "red" : e.action.includes("approval") || e.action.includes("mismatch") ? "amber" : "slate"}>{e.action}</Badge></td>
                  <td className="px-4 py-2 text-slate-700">{e.summary}</td>
                  <td className="px-4 py-2">{e.work_order_id && <Link onClick={(ev) => ev.stopPropagation()} to={`/work-orders/${e.work_order_id}`} className="text-xs text-slate-500 hover:underline">open</Link>}</td>
                </tr>
                {open === e.id && (
                  <tr key={`${e.id}-d`}><td colSpan={6} className="bg-slate-50 px-4 py-3">
                    <pre className="overflow-x-auto whitespace-pre-wrap font-mono text-[11px] text-slate-600">{JSON.stringify(e.details, null, 2)}</pre>
                    <p className="mt-2 font-mono text-[10px] text-slate-400">hash {e.hash.slice(0, 24)}… ← prev {e.prev_hash.slice(0, 24)}…</p>
                  </td></tr>
                )}
              </Fragment>
            ))}
          </Table>
        )}
      </Card>
    </Page>
  );
}
