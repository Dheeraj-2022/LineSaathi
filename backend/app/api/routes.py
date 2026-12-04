from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Body, Depends, File, Form, Query, UploadFile
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from app.api.deps import current_actor, idempotency_key, require, store_dep
from app.config import get_settings
from app.core.context import Actor, Tenant, effective_limit
from app.core.errors import Forbidden, NotFound, ValidationFailed
from app.core.permissions import ROLE_LABELS, Role
from app.db.store import DocumentStore
from app.services import analytics, baseline, documents, knowledge, voice_quality
from app.services.admin import AdminService
from app.services.audit import verify_chain
from app.services.gate import WriteGate
from app.services.handover import generate_handover
from app.services.views import decorate, visible_work_orders, workflow_snapshot

router = APIRouter(prefix="/api")


def T(actor: Actor, store: DocumentStore) -> Tenant:
    return Tenant(store, actor.org_id)


def _strip(u: dict) -> dict:
    return {k: v for k, v in u.items() if k != "password_hash"}


# =================================================================== system
@router.get("/system/status", tags=["system"])
async def system_status(actor: Actor = Depends(current_actor), store: DocumentStore = Depends(store_dep)):
    from app.agent.gemini import verify_models

    s = get_settings()
    integ = T(actor, store).list("integration_configs")
    return {
        "store_backend": store.backend_name,
        "gemini": {"enabled": s.gemini_enabled, "live_model": s.gemini_live_model, "text_model": s.gemini_text_model,
                   "via": "vertex" if s.gemini_use_vertex else "gemini_api", "verification": await verify_models()},
        "voice_modes": ["gemini_live", "gemini_text"] if s.gemini_enabled else ["offline"],
        "google_chat": bool(s.google_chat_webhook_url), "bigquery_audit": bool(s.bigquery_audit_table),
        "integrations": [{"kind": i["kind"], "label": i["label"], "mode": i["mode"], "enabled": i["enabled"]} for i in integ],
    }


# =================================================================== organisation & admin
class OrgPatch(BaseModel):
    name: str | None = None
    role_limits: dict[str, float] | None = None
    languages: list[str] | None = None
    onboarding_complete: bool | None = None


@router.get("/org", tags=["org"])
def get_org(actor: Actor = Depends(current_actor), store: DocumentStore = Depends(store_dep)):
    org = store.get("organizations", actor.org_id)
    return {**org, "role_labels": {r.value: ROLE_LABELS[r] for r in Role}}


@router.patch("/org", tags=["org"])
def patch_org(body: OrgPatch, actor: Actor = Depends(require("admin.manage")), store: DocumentStore = Depends(store_dep)):
    return AdminService(store, actor).update_settings(name=body.name, role_limits=body.role_limits, languages=body.languages,
                                                      onboarding_complete=body.onboarding_complete)


class FactoryIn(BaseModel):
    name: str = Field(min_length=2)
    location: str = ""
    timezone: str = "Asia/Kolkata"


class LineIn(BaseModel):
    factory_id: str
    name: str = Field(min_length=1)
    number: str | None = None


@router.get("/factories", tags=["org"])
def list_factories(actor: Actor = Depends(current_actor), store: DocumentStore = Depends(store_dep)):
    return T(actor, store).list("factories", order_by="name")


@router.post("/factories", status_code=201, tags=["org"])
def create_factory(body: FactoryIn, actor: Actor = Depends(require("admin.manage")), store: DocumentStore = Depends(store_dep)):
    return AdminService(store, actor).create_factory(body.name, body.location, body.timezone)


@router.get("/lines", tags=["org"])
def list_lines(actor: Actor = Depends(current_actor), store: DocumentStore = Depends(store_dep)):
    return T(actor, store).list("lines", order_by="name")


@router.post("/lines", status_code=201, tags=["org"])
def create_line(body: LineIn, actor: Actor = Depends(require("admin.manage")), store: DocumentStore = Depends(store_dep)):
    return AdminService(store, actor).create_line(body.factory_id, body.name, body.number)


class UserIn(BaseModel):
    name: str = Field(min_length=2)
    email: str
    role: Literal["technician", "supervisor", "maintenance_head", "plant_admin"]
    password: str = Field(min_length=8)
    line_ids: list[str] = []
    factory_id: str | None = None
    preferred_language: str = "hi"
    approval_limit: float | None = None
    phone: str | None = None


class UserPatch(BaseModel):
    name: str | None = None
    role: str | None = None
    approval_limit: float | None = None
    clear_approval_limit: bool = False
    line_ids: list[str] | None = None
    factory_id: str | None = None
    preferred_language: str | None = None
    active: bool | None = None
    phone: str | None = None


@router.get("/users", tags=["org"])
def list_users(actor: Actor = Depends(current_actor), store: DocumentStore = Depends(store_dep)):
    if not (actor.can("admin.manage") or actor.can("approval.read")):
        raise Forbidden("Only supervisors, maintenance heads and admins can list users")
    org = store.get("organizations", actor.org_id)
    return [{**_strip(u), "effective_limit": effective_limit(u, org), "role_label": ROLE_LABELS[Role(u["role"])]}
            for u in T(actor, store).list("users", order_by="name")]


@router.post("/users", status_code=201, tags=["org"])
def create_user(body: UserIn, actor: Actor = Depends(require("admin.manage")), store: DocumentStore = Depends(store_dep)):
    return AdminService(store, actor).create_user(body.model_dump())


@router.patch("/users/{user_id}", tags=["org"])
def patch_user(user_id: str, body: UserPatch, actor: Actor = Depends(require("admin.manage")), store: DocumentStore = Depends(store_dep)):
    patch = body.model_dump(exclude_unset=True, exclude={"clear_approval_limit"})
    if body.clear_approval_limit:
        patch["approval_limit"] = None
    return AdminService(store, actor).update_user(user_id, patch)


# =================================================================== assets
class AssetIn(BaseModel):
    code: str = Field(min_length=2)
    name: str = Field(min_length=2)
    type: str
    line_id: str
    make: str | None = None
    model: str | None = None
    criticality: Literal["low", "medium", "high"] = "medium"
    aliases: list[str] = []
    type_keywords: list[str] | None = None
    compatible_parts: list[str] = []


@router.get("/assets", tags=["assets"])
def list_assets(actor: Actor = Depends(require("asset.read")), store: DocumentStore = Depends(store_dep)):
    t = T(actor, store)
    lines = {l["id"]: l["name"] for l in t.list("lines")}
    return [{**a, "line_name": lines.get(a["line_id"])} for a in t.list("assets", order_by="code")]


@router.get("/assets/{asset_id}", tags=["assets"])
def get_asset(asset_id: str, actor: Actor = Depends(require("asset.read")), store: DocumentStore = Depends(store_dep)):
    t = T(actor, store)
    a = t.get("assets", asset_id)
    line = t.find("lines", a["line_id"])
    parts = [knowledge.inventory_status(t, pn) for pn in a.get("compatible_parts", [])]
    docs = [{**d, "citation": knowledge.citation(d), "provenance": d.get("provenance", knowledge.SAMPLE_PROVENANCE)}
            for d in knowledge.retrievable_chunks(t, a)][:200]
    wos = [decorate(w) for w in t.list("work_orders", [("asset_id", "==", asset_id)], order_by="reported_at", desc=True, limit=20)]
    return {"asset": {**a, "line_name": (line or {}).get("name")}, "history": knowledge.asset_history(t, asset_id, 50)["records"],
            "parts": parts, "documents": docs, "work_orders": wos}


@router.post("/assets", status_code=201, tags=["assets"])
def create_asset(body: AssetIn, actor: Actor = Depends(require("admin.manage")), store: DocumentStore = Depends(store_dep)):
    return AdminService(store, actor).create_asset(body.model_dump())


@router.patch("/assets/{asset_id}", tags=["assets"])
def patch_asset(asset_id: str, body: dict = Body(...), actor: Actor = Depends(require("admin.manage")), store: DocumentStore = Depends(store_dep)):
    return AdminService(store, actor).update_asset(asset_id, body)


class ResolveIn(BaseModel):
    text: str
    line: str | None = None


@router.post("/assets/resolve", tags=["assets"])
def resolve_asset(body: ResolveIn, actor: Actor = Depends(require("asset.read")), store: DocumentStore = Depends(store_dep)):
    return knowledge.resolve_asset(T(actor, store), body.text, body.line)


# =================================================================== parts, inventory, causes, documents
class SupplierIn(BaseModel):
    name: str
    price: float = Field(gt=0)
    lead_time_days: int = Field(ge=0, default=1)
    type: Literal["local_dealer", "oem", "distributor"] = "local_dealer"


class PartIn(BaseModel):
    part_number: str = Field(min_length=2)
    name: str
    category: str = "general"
    unit: str = "nos"
    description: str = ""
    suppliers: list[SupplierIn] = []


@router.get("/parts", tags=["inventory"])
def list_parts(actor: Actor = Depends(require("inventory.read")), store: DocumentStore = Depends(store_dep)):
    return T(actor, store).list("spare_parts", order_by="part_number")


@router.post("/parts", status_code=201, tags=["inventory"])
def create_part(body: PartIn, actor: Actor = Depends(require("admin.manage")), store: DocumentStore = Depends(store_dep)):
    return AdminService(store, actor).create_part(body.model_dump())


@router.patch("/parts/{part_id}", tags=["inventory"])
def patch_part(part_id: str, body: dict = Body(...), actor: Actor = Depends(require("admin.manage")), store: DocumentStore = Depends(store_dep)):
    return AdminService(store, actor).update_part(part_id, body)


@router.get("/inventory", tags=["inventory"])
def list_inventory(actor: Actor = Depends(require("inventory.read")), store: DocumentStore = Depends(store_dep)):
    t = T(actor, store)
    parts = {p["part_number"]: p for p in t.list("spare_parts")}
    out = []
    for i in t.list("inventory", order_by="part_number"):
        p = parts.get(i["part_number"], {})
        avail = max(0.0, float(i["on_hand"]) - float(i.get("reserved", 0)))
        out.append({**i, "part_name": p.get("name"), "category": p.get("category"), "available": avail,
                    "below_reorder": avail <= float(i.get("reorder_level", 0)), "suppliers": p.get("suppliers", [])})
    return out


class InventoryIn(BaseModel):
    part_number: str
    location: str
    on_hand: float = Field(ge=0)
    reorder_level: float = Field(ge=0, default=0)


@router.post("/inventory", status_code=201, tags=["inventory"])
def upsert_inventory(body: InventoryIn, actor: Actor = Depends(require("admin.manage")), store: DocumentStore = Depends(store_dep)):
    return AdminService(store, actor).upsert_inventory(body.part_number, body.location, body.on_hand, body.reorder_level)


class MismatchIn(BaseModel):
    part_number: str
    physical_count: float = Field(ge=0)
    work_order_id: str | None = None
    note: str = ""


@router.post("/inventory/mismatch", tags=["inventory"])
def flag_mismatch(body: MismatchIn, actor: Actor = Depends(require("inventory.flag")), store: DocumentStore = Depends(store_dep)):
    return WriteGate(store).report_stock_mismatch(actor, part_number=body.part_number, physical_count=body.physical_count,
                                                  wo_id=body.work_order_id, note=body.note)


class RecountIn(BaseModel):
    counted_quantity: float = Field(ge=0)
    note: str = ""


@router.post("/inventory/{inventory_id}/recount", tags=["inventory"])
def recount(inventory_id: str, body: RecountIn, actor: Actor = Depends(require("inventory.manage")), store: DocumentStore = Depends(store_dep)):
    return WriteGate(store).resolve_stock_count(actor, inventory_id=inventory_id, counted_quantity=body.counted_quantity, note=body.note)


@router.get("/cause-codes", tags=["inventory"])
def list_causes(actor: Actor = Depends(current_actor), store: DocumentStore = Depends(store_dep)):
    return T(actor, store).list("cause_codes", order_by="code")


@router.post("/cause-codes", status_code=201, tags=["inventory"])
def create_cause(body: dict = Body(...), actor: Actor = Depends(require("admin.manage")), store: DocumentStore = Depends(store_dep)):
    return AdminService(store, actor).create_cause_code(body)


@router.get("/documents", tags=["knowledge"])
def list_documents(actor: Actor = Depends(current_actor), store: DocumentStore = Depends(store_dep)):
    t = T(actor, store)
    return t.list("manuals", order_by="title") + t.list("sops", order_by="title")


@router.get("/documents/search", tags=["knowledge"])
def search_documents(q: str, asset_id: str | None = None, actor: Actor = Depends(current_actor), store: DocumentStore = Depends(store_dep)):
    t = T(actor, store)
    return knowledge.search_documents(t, q, t.get("assets", asset_id) if asset_id else None, limit=6)


class DocIn(BaseModel):
    doc_type: Literal["manual", "sop"]
    title: str
    section: str = ""
    content: str = Field(min_length=10)
    asset_types: list[str] = []
    asset_codes: list[str] = []
    safety: bool = False


@router.post("/documents", status_code=201, tags=["knowledge"])
def create_document(body: DocIn, actor: Actor = Depends(require("admin.manage")), store: DocumentStore = Depends(store_dep)):
    svc = AdminService(store, actor)
    return svc._create("manuals" if body.doc_type == "manual" else "sops", "doc_", body.model_dump(), "document.created",
                       f"{body.doc_type.upper()} '{body.title}' added")


@router.get("/documents/library", tags=["knowledge"])
def document_library(actor: Actor = Depends(require("asset.read")), store: DocumentStore = Depends(store_dep)):
    """Uploaded OEM manuals / SOPs, demo-sample count, and which machines still lack a real OEM manual."""
    return documents.library(T(actor, store))


@router.post("/documents/upload", status_code=201, tags=["knowledge"])
async def upload_document(file: UploadFile = File(...), title: str = Form(""), doc_type: Literal["manual", "sop"] = Form("manual"),
                          make: str = Form(""), model: str = Form(""), revision: str = Form(""), language: str = Form("en"),
                          asset_types: str = Form(""), asset_codes: str = Form(""),
                          actor: Actor = Depends(require("admin.manage")), store: DocumentStore = Depends(store_dep)):
    raw = await file.read()
    split = lambda s: [x.strip() for x in s.replace(";", ",").split(",") if x.strip()]  # noqa: E731
    # in a worker thread: extraction (and OCR of scanned pages, one Gemini call per page) must not block the event loop
    return await run_in_threadpool(documents.ingest_document, store, actor, filename=file.filename or "upload", raw=raw, title=title,
                                   doc_type=doc_type, make=make, model=model, revision=revision, language=language,
                                   asset_types=split(asset_types), asset_codes=split(asset_codes))


class WithdrawIn(BaseModel):
    reason: str = ""


@router.post("/documents/library/{lib_id}/withdraw", tags=["knowledge"])
def withdraw_document(lib_id: str, body: WithdrawIn = Body(default=WithdrawIn()), actor: Actor = Depends(require("admin.manage")),
                      store: DocumentStore = Depends(store_dep)):
    return documents.withdraw_document(store, actor, lib_id, body.reason)


@router.post("/import/{kind}", tags=["org"])
async def import_csv(kind: str, file: UploadFile = File(...), actor: Actor = Depends(require("admin.manage")),
                     store: DocumentStore = Depends(store_dep)):
    raw = await file.read()
    if len(raw) > 2_000_000:
        raise ValidationFailed("CSV larger than 2 MB")
    return AdminService(store, actor).import_csv(kind, raw.decode("utf-8-sig"))


@router.get("/analytics/baseline", tags=["analytics"])
def get_baseline(actor: Actor = Depends(require("analytics.read")), store: DocumentStore = Depends(store_dep)):
    """Before (plant's own breakdown register) vs with LineSaathi. Replaces third-party survey figures."""
    return baseline.baseline_report(T(actor, store))


@router.get("/analytics/voice-quality", tags=["analytics"])
def get_voice_quality(days: int = Query(30, ge=1, le=365), actor: Actor = Depends(require("analytics.read")),
                      store: DocumentStore = Depends(store_dep)):
    """Floor noise (SNR), clipping, barge-in behaviour and read-back rejections by noise band."""
    return voice_quality.voice_quality(T(actor, store), days)


@router.post("/baseline/import", status_code=201, tags=["analytics"])
async def import_baseline(file: UploadFile = File(...), label: str = Form(""), actor: Actor = Depends(require("admin.manage")),
                          store: DocumentStore = Depends(store_dep)):
    raw = await file.read()
    if len(raw) > 5_000_000:
        raise ValidationFailed("Register CSV larger than 5 MB")
    return baseline.import_register(store, actor, filename=file.filename or "register.csv", text=raw.decode("utf-8-sig"), label=label)


@router.get("/integrations", tags=["org"])
def list_integrations(actor: Actor = Depends(current_actor), store: DocumentStore = Depends(store_dep)):
    return T(actor, store).list("integration_configs", order_by="kind")


class IntegrationPatch(BaseModel):
    enabled: bool
    settings: dict[str, Any] = {}


@router.patch("/integrations/{kind}", tags=["org"])
def patch_integration(kind: str, body: IntegrationPatch, actor: Actor = Depends(require("admin.manage")), store: DocumentStore = Depends(store_dep)):
    return AdminService(store, actor).update_integration(kind, body.enabled, body.settings)


# =================================================================== work orders
class WorkOrderIn(BaseModel):
    asset_id: str
    symptoms: str = Field(min_length=3)
    severity: Literal["low", "medium", "high", "critical"] = "high"
    language: str = "en"


@router.get("/work-orders", tags=["work-orders"])
def list_work_orders(state: str | None = None, open_only: bool = Query(False, alias="open"), asset_id: str | None = None,
                     actor: Actor = Depends(require("workorder.read")), store: DocumentStore = Depends(store_dep)):
    f = []
    if state:
        f.append(("state", "==", state))
    if asset_id:
        f.append(("asset_id", "==", asset_id))
    rows = [decorate(w) for w in visible_work_orders(T(actor, store), actor, f)]
    return [w for w in rows if w["is_open"]] if open_only else rows


@router.post("/work-orders", status_code=201, tags=["work-orders"])
def create_work_order(body: WorkOrderIn, actor: Actor = Depends(require("workorder.create")), store: DocumentStore = Depends(store_dep),
                      idem: str | None = Depends(idempotency_key)):
    return WriteGate(store).open_work_order(actor, asset_id=body.asset_id, symptoms=body.symptoms, severity=body.severity,
                                            language=body.language, reported_text=body.symptoms, idem_key=idem)


def _visible_wo(actor: Actor, store: DocumentStore, wo_id: str) -> dict:
    t = T(actor, store)
    wo = t.get("work_orders", wo_id)
    if not any(w["id"] == wo_id for w in visible_work_orders(t, actor, [("id", "==", wo_id)])):
        raise NotFound("Work order not found")
    return wo


@router.get("/work-orders/{wo_id}", tags=["work-orders"])
def get_work_order(wo_id: str, actor: Actor = Depends(require("workorder.read")), store: DocumentStore = Depends(store_dep)):
    _visible_wo(actor, store, wo_id)
    t = T(actor, store)
    snap = workflow_snapshot(t, wo_id)
    snap["audit"] = t.list("audit_events", [("work_order_id", "==", wo_id)], order_by="seq")
    snap["transcript"] = t.list("transcript_entries", [("work_order_id", "==", wo_id)], order_by="at")
    snap["tool_executions"] = t.list("tool_executions", [("work_order_id", "==", wo_id)], order_by="at")
    snap["approvals"] = [t.find("approval_requests", a) for a in snap["work_order"].get("approval_request_ids", [])]
    snap["decisions"] = t.list("approval_decisions", [("work_order_id", "==", wo_id)], order_by="at")
    snap["proposals"] = t.list("proposals", [("work_order_id", "==", wo_id)], order_by="created_at")
    return snap


@router.get("/work-orders/{wo_id}/diagnosis-candidates", tags=["work-orders"])
def diagnosis_candidates(wo_id: str, actor: Actor = Depends(require("workorder.read")), store: DocumentStore = Depends(store_dep)):
    wo = _visible_wo(actor, store, wo_id)
    t = T(actor, store)
    return knowledge.diagnosis_candidates(t, t.get("assets", wo["asset_id"]), wo["symptoms"])


@router.post("/work-orders/{wo_id}/history", tags=["work-orders"])
def wo_history(wo_id: str, actor: Actor = Depends(require("workorder.execute")), store: DocumentStore = Depends(store_dep)):
    t = T(actor, store)
    wo = t.get("work_orders", wo_id)
    h = knowledge.asset_history(t, wo["asset_id"])
    WriteGate(store).record_history_retrieved(actor, wo_id, [r["id"] for r in h["records"]])
    return h


class DiagnosisIn(BaseModel):
    cause_code: str
    recommended_action: str
    part_numbers: list[str] = []


@router.post("/work-orders/{wo_id}/diagnosis", tags=["work-orders"])
def wo_diagnosis(wo_id: str, body: DiagnosisIn, actor: Actor = Depends(require("workorder.execute")), store: DocumentStore = Depends(store_dep)):
    return WriteGate(store).record_diagnosis(actor, wo_id, cause_code=body.cause_code, recommended_action=body.recommended_action,
                                             part_numbers=body.part_numbers, proposed_by="technician-ui")


class InvCheckIn(BaseModel):
    part_number: str
    quantity: int = Field(ge=1, le=50, default=1)


@router.post("/work-orders/{wo_id}/inventory-check", tags=["work-orders"])
def wo_inventory(wo_id: str, body: InvCheckIn, actor: Actor = Depends(require("workorder.execute")), store: DocumentStore = Depends(store_dep)):
    return WriteGate(store).record_inventory_check(actor, wo_id, body.part_number, body.quantity)


class ProposalIn(BaseModel):
    kind: Literal["reserve_part", "purchase_request", "record_restart"]
    params: dict[str, Any] = {}
    language: str = "en"


@router.post("/work-orders/{wo_id}/proposals", status_code=201, tags=["work-orders"])
def create_proposal(wo_id: str, body: ProposalIn, actor: Actor = Depends(require("workorder.execute")), store: DocumentStore = Depends(store_dep)):
    return WriteGate(store).create_proposal(actor, wo_id, body.kind, body.params, proposed_by="technician-ui", language=body.language)


class ConfirmIn(BaseModel):
    utterance: str = "Confirmed in app"


@router.post("/proposals/{proposal_id}/confirm", tags=["work-orders"])
def confirm_proposal(proposal_id: str, body: ConfirmIn = Body(default=ConfirmIn()), actor: Actor = Depends(require("workorder.execute")),
                     store: DocumentStore = Depends(store_dep), idem: str | None = Depends(idempotency_key)):
    return WriteGate(store).confirm_proposal(actor, proposal_id, utterance=body.utterance, channel="ui", idem_key=idem)


class ReasonIn(BaseModel):
    reason: str = ""


@router.post("/proposals/{proposal_id}/cancel", tags=["work-orders"])
def cancel_proposal(proposal_id: str, body: ReasonIn = Body(default=ReasonIn()), actor: Actor = Depends(require("workorder.execute")),
                    store: DocumentStore = Depends(store_dep)):
    return WriteGate(store).cancel_proposal(actor, proposal_id, body.reason)


class PartQty(BaseModel):
    part_number: str
    quantity: int = Field(ge=1, le=50)


class RestartIn(BaseModel):
    restart_ok: bool
    cause_code: str | None = None
    action_taken: str | None = None
    parts_consumed: list[PartQty] = []
    notes: str = ""


@router.post("/work-orders/{wo_id}/restart", tags=["work-orders"])
def restart(wo_id: str, body: RestartIn, actor: Actor = Depends(require("workorder.execute")), store: DocumentStore = Depends(store_dep),
            idem: str | None = Depends(idempotency_key)):
    return WriteGate(store).restart_direct(actor, wo_id, body.model_dump(), idem_key=idem)


@router.post("/work-orders/{wo_id}/close", tags=["work-orders"])
def close(wo_id: str, actor: Actor = Depends(require("workorder.execute")), store: DocumentStore = Depends(store_dep)):
    return WriteGate(store).close_work_order(actor, wo_id)


@router.post("/work-orders/{wo_id}/cancel", tags=["work-orders"])
def cancel_wo(wo_id: str, body: ReasonIn, actor: Actor = Depends(require("workorder.cancel")), store: DocumentStore = Depends(store_dep)):
    return WriteGate(store).cancel_work_order(actor, wo_id, body.reason)


# =================================================================== approvals & purchase requests
@router.get("/approvals", tags=["approvals"])
def list_approvals(status: str | None = None, mine: bool = False, actor: Actor = Depends(require("approval.read")),
                   store: DocumentStore = Depends(store_dep)):
    f = [("status", "==", status)] if status else []
    rows = T(actor, store).list("approval_requests", f, order_by="created_at", desc=True)
    if mine:
        rows = [a for a in rows if a["assigned_to"] == actor.user_id]
    return [{**a, "can_decide": a["status"] == "pending" and float(a["amount"]) <= actor.approval_limit and a["requested_by"] != actor.user_id}
            for a in rows]


@router.get("/approvals/{approval_id}", tags=["approvals"])
def get_approval(approval_id: str, actor: Actor = Depends(require("approval.read")), store: DocumentStore = Depends(store_dep)):
    t = T(actor, store)
    a = t.get("approval_requests", approval_id)
    wo = t.get("work_orders", a["work_order_id"])
    return {"approval": a, "work_order": decorate(wo), "decisions": t.list("approval_decisions", [("approval_request_id", "==", approval_id)]),
            "audit": t.list("audit_events", [("work_order_id", "==", wo["id"])], order_by="seq"),
            "transcript": t.list("transcript_entries", [("work_order_id", "==", wo["id"])], order_by="at"),
            "viewer": {"limit": actor.approval_limit, "can_decide": a["status"] == "pending" and float(a["amount"]) <= actor.approval_limit
                       and a["requested_by"] != actor.user_id}}


class DecisionIn(BaseModel):
    decision: Literal["approve", "reject"]
    reason: str = ""


@router.post("/approvals/{approval_id}/decision", tags=["approvals"])
def decide(approval_id: str, body: DecisionIn, actor: Actor = Depends(require("approval.decide")), store: DocumentStore = Depends(store_dep),
           idem: str | None = Depends(idempotency_key)):
    return WriteGate(store).decide_approval(actor, approval_id, decision=body.decision, reason=body.reason, idem_key=idem)


@router.get("/purchase-requests", tags=["approvals"])
def list_prs(actor: Actor = Depends(require("purchase.read")), store: DocumentStore = Depends(store_dep)):
    rows = T(actor, store).list("purchase_requests", order_by="created_at", desc=True)
    if actor.role == Role.TECHNICIAN.value:
        visible = {w["id"] for w in visible_work_orders(T(actor, store), actor)}
        rows = [r for r in rows if r["work_order_id"] in visible]
    return rows


class PrStatusIn(BaseModel):
    status: Literal["ordered", "received", "cancelled"]


@router.post("/purchase-requests/{pr_id}/status", tags=["approvals"])
def pr_status(pr_id: str, body: PrStatusIn, actor: Actor = Depends(require("purchase.manage")), store: DocumentStore = Depends(store_dep)):
    return WriteGate(store).update_purchase_status(actor, pr_id, body.status)


# =================================================================== audit, analytics, handovers, notifications
@router.get("/audit", tags=["audit"])
def list_audit(work_order_id: str | None = None, action: str | None = None, limit: int = Query(200, le=1000),
               actor: Actor = Depends(current_actor), store: DocumentStore = Depends(store_dep)):
    if not actor.can("audit.read"):
        if not work_order_id:
            raise Forbidden("Technicians can view the audit trail of their own work orders only")
        _visible_wo(actor, store, work_order_id)
    f = []
    if work_order_id:
        f.append(("work_order_id", "==", work_order_id))
    if action:
        f.append(("action", "==", action))
    return T(actor, store).list("audit_events", f, order_by="seq", desc=True, limit=limit)


@router.get("/audit/verify", tags=["audit"])
def audit_verify(actor: Actor = Depends(require("audit.read")), store: DocumentStore = Depends(store_dep)):
    return verify_chain(store, actor.org_id)


@router.get("/analytics/kpis", tags=["analytics"])
def get_kpis(days: int = Query(90, ge=1, le=730), actor: Actor = Depends(require("analytics.read")), store: DocumentStore = Depends(store_dep)):
    return analytics.kpis(T(actor, store), days)


@router.get("/dashboard", tags=["analytics"])
def dashboard(actor: Actor = Depends(current_actor), store: DocumentStore = Depends(store_dep)):
    t = T(actor, store)
    wos = [decorate(w) for w in visible_work_orders(t, actor)]
    out: dict[str, Any] = {"open_work_orders": [w for w in wos if w["is_open"]], "recent_closed": [w for w in wos if w["state"] == "CLOSED"][:8]}
    if actor.can("approval.read"):
        pend = t.list("approval_requests", [("status", "==", "pending")], order_by="created_at", desc=True)
        out["pending_approvals"] = [{**a, "can_decide": float(a["amount"]) <= actor.approval_limit and a["requested_by"] != actor.user_id} for a in pend]
    if actor.can("analytics.read"):
        out["kpis"] = analytics.kpis(t, 90)
    inv = list_inventory(actor, store)
    out["shortages"] = [i for i in inv if i["below_reorder"]]
    out["mismatches"] = [i for i in inv if i.get("mismatch_flag")]
    out["recent_activity"] = t.list("audit_events", order_by="seq", desc=True, limit=12) if actor.can("audit.read") else []
    return out


class HandoverIn(BaseModel):
    hours: int = Field(8, ge=1, le=72)
    languages: list[str] = ["en", "hi", "ta", "kn", "te"]
    factory_id: str | None = None


@router.get("/handovers", tags=["handover"])
def list_handovers(actor: Actor = Depends(require("handover.read")), store: DocumentStore = Depends(store_dep)):
    return T(actor, store).list("shift_handovers", order_by="generated_at", desc=True, limit=30)


@router.post("/handovers", status_code=201, tags=["handover"])
def create_handover(body: HandoverIn, actor: Actor = Depends(require("handover.generate")), store: DocumentStore = Depends(store_dep)):
    return generate_handover(store, actor, hours=body.hours, factory_id=body.factory_id, languages=body.languages)


@router.get("/notifications", tags=["notifications"])
def notifications(actor: Actor = Depends(current_actor), store: DocumentStore = Depends(store_dep)):
    return T(actor, store).list("notifications", [("user_id", "==", actor.user_id)], order_by="created_at", desc=True, limit=50)


@router.post("/notifications/{nid}/read", tags=["notifications"])
def mark_read(nid: str, actor: Actor = Depends(current_actor), store: DocumentStore = Depends(store_dep)):
    n = T(actor, store).get("notifications", nid)
    if n["user_id"] != actor.user_id:
        raise NotFound("Notification not found")
    store.update("notifications", nid, {"read": True})
    return {"ok": True}


@router.get("/voice-sessions", tags=["voice"])
def voice_sessions(actor: Actor = Depends(require("audit.read")), store: DocumentStore = Depends(store_dep)):
    return T(actor, store).list("voice_sessions", order_by="started_at", desc=True, limit=50)
