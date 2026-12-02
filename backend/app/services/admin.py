"""Organisation onboarding and master-data administration (plant administrator)."""
from __future__ import annotations

import csv
import io
import re

from app.adapters.base import TallyCsvAdapter
from app.core.context import Actor, Tenant
from app.core.errors import Conflict, NotFound, ValidationFailed
from app.core.permissions import APPROVAL_CHAIN, DEFAULT_ROLE_LIMITS, Role
from app.core.security import hash_password
from app.core.util import new_id, now_iso
from app.db.store import DocumentStore, Txn
from app.services.audit import UnitOfWork, publish_sinks

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

INTEGRATION_KINDS = {
    "cmms": "CMMS work-order sync", "erp": "ERP purchase orders", "tally": "Tally stock import (CSV)",
    "inventory": "Stores inventory", "google_chat": "Google Chat approval cards", "bigquery": "BigQuery audit mirror",
}


def default_settings() -> dict:
    return {"currency": "INR", "role_limits": dict(DEFAULT_ROLE_LIMITS), "approval_chain": list(APPROVAL_CHAIN),
            "languages": ["hi", "en", "ta", "kn", "te"], "require_spoken_readback": True}


def _audited(store: DocumentStore, actor: Actor | None, org_id: str, writes, action: str, entity_type: str, entity_id: str,
             summary: str, details: dict | None = None):
    def body(txn: Txn):
        uow = UnitOfWork(txn, org_id)
        result = writes(txn)
        uow.audit(action, actor=actor, entity_type=entity_type, entity_id=entity_id, summary=summary, details=details)
        uow.flush()
        return result, uow.events

    result, events = store.transaction(body)
    publish_sinks(events)
    return result


def _email_taken(store: DocumentStore, email: str) -> bool:
    return bool(store.query("users", [("email", "==", email.lower())], limit=1))


def register_organization(store: DocumentStore, *, org_name: str, admin_name: str, email: str, password: str,
                          phone: str | None = None) -> dict:
    if len(org_name.strip()) < 3:
        raise ValidationFailed("Organisation name must be at least 3 characters")
    if not EMAIL_RE.match(email):
        raise ValidationFailed("Enter a valid email address")
    if len(password) < 8:
        raise ValidationFailed("Password must be at least 8 characters")
    if _email_taken(store, email):
        raise Conflict("An account with this email already exists")
    org_id = new_id("org_")
    user_id = new_id("usr_")
    ts = now_iso()
    org = {"name": org_name.strip(), "created_at": ts, "settings": default_settings(), "onboarding_complete": False}
    user = {"org_id": org_id, "email": email.lower(), "name": admin_name.strip(), "password_hash": hash_password(password),
            "role": Role.PLANT_ADMIN.value, "approval_limit": None, "line_ids": [], "factory_id": None, "preferred_language": "en",
            "active": True, "phone": phone, "created_at": ts}

    def writes(txn: Txn):
        txn.create("organizations", org_id, {**org, "id": org_id})
        txn.create("users", user_id, user)
        for kind, label in INTEGRATION_KINDS.items():
            txn.create("integration_configs", f"{org_id}_{kind}", {"org_id": org_id, "kind": kind, "label": label, "mode": "csv_import" if kind == "tally" else "development",
                                                                    "enabled": kind in ("cmms", "erp", "tally"), "settings": {}, "updated_at": ts})
        return None

    actor = Actor(user_id, org_id, Role.PLANT_ADMIN.value, admin_name, 0)
    _audited(store, actor, org_id, writes, "organization.registered", "organization", org_id, f"Organisation '{org_name}' registered")
    return {"org": {**org, "id": org_id}, "user": {**user, "id": user_id}}


class AdminService:
    def __init__(self, store: DocumentStore, actor: Actor):
        actor.require("admin.manage")
        self.store, self.actor, self.t = store, actor, Tenant(store, actor.org_id)

    def _create(self, coll: str, prefix: str, data: dict, action: str, summary: str) -> dict:
        doc_id = new_id(prefix)
        doc = {**data, "org_id": self.actor.org_id, "created_at": now_iso()}
        _audited(self.store, self.actor, self.actor.org_id, lambda txn: txn.create(coll, doc_id, doc), action, coll, doc_id, summary)
        return {**doc, "id": doc_id}

    def _update(self, coll: str, doc_id: str, patch: dict, action: str, summary: str) -> dict:
        cur = self.t.get(coll, doc_id)
        patch = {**patch, "updated_at": now_iso()}
        _audited(self.store, self.actor, self.actor.org_id, lambda txn: txn.update(coll, doc_id, patch), action, coll, doc_id, summary,
                 {"before": {k: cur.get(k) for k in patch if k != "updated_at"}, "after": patch})
        return {**cur, **patch}

    # --- organisation
    def update_settings(self, *, name: str | None, role_limits: dict | None, languages: list[str] | None,
                        onboarding_complete: bool | None = None) -> dict:
        org = self.store.get("organizations", self.actor.org_id)
        settings = dict(org["settings"])
        if role_limits is not None:
            for role, v in role_limits.items():
                if role not in DEFAULT_ROLE_LIMITS:
                    raise ValidationFailed(f"Unknown role '{role}'")
                if v is None or float(v) < 0:
                    raise ValidationFailed("Limits must be zero or more")
            settings["role_limits"] = {**settings["role_limits"], **{k: float(v) for k, v in role_limits.items()}}
        if languages is not None:
            settings["languages"] = languages
        patch = {"settings": settings, "updated_at": now_iso()}
        if name:
            patch["name"] = name.strip()
        if onboarding_complete is not None:
            patch["onboarding_complete"] = onboarding_complete
        _audited(self.store, self.actor, self.actor.org_id, lambda txn: txn.update("organizations", self.actor.org_id, patch),
                 "organization.settings_updated", "organization", self.actor.org_id, "Organisation settings updated",
                 {"role_limits": settings["role_limits"]})
        return {**org, **patch}

    # --- factories & lines
    def create_factory(self, name: str, location: str, timezone: str = "Asia/Kolkata") -> dict:
        if len(name.strip()) < 2:
            raise ValidationFailed("Factory name is required")
        return self._create("factories", "fac_", {"name": name.strip(), "location": location, "timezone": timezone},
                            "factory.created", f"Factory '{name}' created")

    def create_line(self, factory_id: str, name: str, number: str | int | None = None) -> dict:
        self.t.get("factories", factory_id)
        num = str(number) if number is not None else "".join(re.findall(r"\d+", name)) or None
        if any(l["factory_id"] == factory_id and l["name"].lower() == name.strip().lower() for l in self.t.list("lines")):
            raise Conflict(f"Line '{name}' already exists in this factory")
        return self._create("lines", "line_", {"factory_id": factory_id, "name": name.strip(), "number": num},
                            "line.created", f"Production line '{name}' created")

    # --- assets
    def create_asset(self, data: dict) -> dict:
        line = self.t.get("lines", data["line_id"])
        code = data["code"].strip().upper()
        if any(a["code"] == code for a in self.t.list("assets")):
            raise Conflict(f"Asset code {code} already exists")
        for pn in data.get("compatible_parts", []):
            if not self.t.first("spare_parts", [("part_number", "==", pn)]):
                raise ValidationFailed(f"Compatible part {pn} is not in the catalogue")
        doc = {"code": code, "name": data["name"].strip(), "type": data["type"], "make": data.get("make"), "model": data.get("model"),
               "line_id": line["id"], "factory_id": line["factory_id"], "criticality": data.get("criticality", "medium"),
               "aliases": [a.strip() for a in data.get("aliases", []) if a.strip()],
               "type_keywords": data.get("type_keywords") or [data["type"].split("_")[-1]],
               "compatible_parts": data.get("compatible_parts", []), "status": "running", "active": True}
        return self._create("assets", "ast_", doc, "asset.registered", f"Asset {code} registered on {line['name']}")

    def update_asset(self, asset_id: str, patch: dict) -> dict:
        allowed = {k: v for k, v in patch.items() if k in {"name", "aliases", "compatible_parts", "criticality", "make", "model", "active", "type_keywords"}}
        return self._update("assets", asset_id, allowed, "asset.updated", f"Asset updated: {', '.join(allowed)}")

    # --- users
    def create_user(self, data: dict) -> dict:
        email = data["email"].strip().lower()
        if not EMAIL_RE.match(email):
            raise ValidationFailed("Enter a valid email address")
        if _email_taken(self.store, email):
            raise Conflict("An account with this email already exists")
        if data["role"] not in {r.value for r in Role}:
            raise ValidationFailed(f"Unknown role {data['role']}")
        if len(data.get("password", "")) < 8:
            raise ValidationFailed("Password must be at least 8 characters")
        for lid in data.get("line_ids", []):
            self.t.get("lines", lid)
        doc = {"email": email, "name": data["name"].strip(), "role": data["role"], "password_hash": hash_password(data["password"]),
               "approval_limit": data.get("approval_limit"), "line_ids": data.get("line_ids", []), "factory_id": data.get("factory_id"),
               "preferred_language": data.get("preferred_language", "hi"), "active": True, "phone": data.get("phone")}
        u = self._create("users", "usr_", doc, "user.created", f"User {doc['name']} created as {data['role']}")
        u.pop("password_hash", None)
        return u

    def update_user(self, user_id: str, patch: dict) -> dict:
        allowed = {k: v for k, v in patch.items() if k in {"name", "role", "approval_limit", "line_ids", "factory_id", "preferred_language", "active", "phone"}}
        if "role" in allowed and allowed["role"] not in {r.value for r in Role}:
            raise ValidationFailed("Unknown role")
        if "approval_limit" in allowed and allowed["approval_limit"] is not None and float(allowed["approval_limit"]) < 0:
            raise ValidationFailed("Limit must be zero or more")
        if user_id == self.actor.user_id and (allowed.get("active") is False or allowed.get("role", Role.PLANT_ADMIN.value) != Role.PLANT_ADMIN.value):
            raise ValidationFailed("You cannot deactivate or demote your own admin account")
        u = self._update("users", user_id, allowed, "user.updated", f"User updated: {', '.join(allowed)}")
        u.pop("password_hash", None)
        return u

    # --- parts / inventory / causes
    def create_part(self, data: dict) -> dict:
        pn = data["part_number"].strip().upper()
        if self.t.first("spare_parts", [("part_number", "==", pn)]):
            raise Conflict(f"Part {pn} already exists")
        for s in data.get("suppliers", []):
            if float(s["price"]) <= 0:
                raise ValidationFailed("Supplier price must be positive")
        doc = {"part_number": pn, "name": data["name"].strip(), "category": data.get("category", "general"), "unit": data.get("unit", "nos"),
               "description": data.get("description", ""), "suppliers": data.get("suppliers", [])}
        return self._create("spare_parts", "prt_", doc, "part.created", f"Spare part {pn} added to catalogue")

    def update_part(self, part_id: str, patch: dict) -> dict:
        allowed = {k: v for k, v in patch.items() if k in {"name", "category", "unit", "description", "suppliers"}}
        return self._update("spare_parts", part_id, allowed, "part.updated", f"Spare part updated: {', '.join(allowed)}")

    def upsert_inventory(self, part_number: str, location: str, on_hand: float, reorder_level: float = 0) -> dict:
        part = self.t.first("spare_parts", [("part_number", "==", part_number.upper())])
        if not part:
            raise NotFound(f"Part {part_number} is not in the catalogue")
        existing = self.t.first("inventory", [("part_number", "==", part["part_number"]), ("location", "==", location)])
        if existing:
            return self._update("inventory", existing["id"], {"on_hand": float(on_hand), "reorder_level": float(reorder_level),
                                                              "last_counted_at": now_iso(), "mismatch_flag": False, "physical_count": None},
                                "inventory.updated", f"Stock {part['part_number']} @ {location} set to {on_hand:g}")
        return self._create("inventory", "inv_", {"part_number": part["part_number"], "location": location, "on_hand": float(on_hand),
                                                  "reserved": 0.0, "reorder_level": float(reorder_level), "last_counted_at": now_iso(),
                                                  "mismatch_flag": False, "physical_count": None},
                            "inventory.created", f"Stock record {part['part_number']} @ {location} created")

    def create_cause_code(self, data: dict) -> dict:
        code = data["code"].strip().upper()
        if self.t.first("cause_codes", [("code", "==", code)]):
            raise Conflict(f"Cause code {code} exists")
        doc = {"code": code, "name": data["name"], "category": data.get("category", "general"), "asset_types": data.get("asset_types", []),
               "symptom_keywords": data.get("symptom_keywords", []), "recommended_action": data.get("recommended_action", ""),
               "part_categories": data.get("part_categories", []), "safety_note": data.get("safety_note")}
        return self._create("cause_codes", "cc_", doc, "cause_code.created", f"Cause code {code} created")

    def update_integration(self, kind: str, enabled: bool, settings: dict) -> dict:
        if kind not in INTEGRATION_KINDS:
            raise ValidationFailed("Unknown integration")
        safe = {k: v for k, v in settings.items() if "secret" not in k.lower() and "password" not in k.lower() and "key" not in k.lower()}
        return self._update("integration_configs", f"{self.actor.org_id}_{kind}", {"enabled": enabled, "settings": safe},
                            "integration.updated", f"Integration {kind} {'enabled' if enabled else 'disabled'}")

    # --- CSV import
    def import_csv(self, kind: str, text: str) -> dict:
        created, updated, errors = 0, 0, []
        if kind in ("inventory", "tally"):
            try:
                rows = TallyCsvAdapter().parse(text)
            except ValueError as e:
                raise ValidationFailed(str(e)) from e
            for i, r in enumerate(rows, start=2):
                try:
                    before = self.t.first("inventory", [("part_number", "==", r["part_number"]), ("location", "==", r["location"] or "Main Stores")])
                    self.upsert_inventory(r["part_number"], r["location"] or "Main Stores", r["quantity"])
                    updated += 1 if before else 0
                    created += 0 if before else 1
                except Exception as e:
                    errors.append(f"Row {i}: {getattr(e, 'message', e)}")
        elif kind in ("assets", "parts", "users"):
            for i, row in enumerate(csv.DictReader(io.StringIO(text)), start=2):
                row = {k.strip().lower(): (v or "").strip() for k, v in row.items() if k}
                try:
                    if kind == "assets":
                        line = next((l for l in self.t.list("lines") if l["name"].lower() == row.get("line", "").lower()), None)
                        if not line:
                            raise ValidationFailed(f"line '{row.get('line')}' not found")
                        self.create_asset({"code": row["code"], "name": row["name"], "type": row.get("type", "machine"), "line_id": line["id"],
                                           "make": row.get("make"), "model": row.get("model"),
                                           "aliases": [a for a in row.get("aliases", "").split("|") if a],
                                           "compatible_parts": [p for p in row.get("compatible_parts", "").split("|") if p]})
                    elif kind == "parts":
                        sups = []
                        if row.get("supplier") and row.get("price"):
                            sups.append({"name": row["supplier"], "price": float(row["price"]), "lead_time_days": int(row.get("lead_time_days") or 3),
                                         "type": row.get("supplier_type", "local_dealer")})
                        self.create_part({"part_number": row["part_number"], "name": row["name"], "category": row.get("category", "general"),
                                          "suppliers": sups})
                    else:
                        lines = [l["id"] for l in self.t.list("lines") if l["name"] in row.get("lines", "").split("|")]
                        self.create_user({"email": row["email"], "name": row["name"], "role": row["role"], "password": row["password"],
                                          "line_ids": lines, "preferred_language": row.get("language", "hi"),
                                          "approval_limit": float(row["approval_limit"]) if row.get("approval_limit") else None})
                    created += 1
                except KeyError as e:
                    errors.append(f"Row {i}: missing column {e}")
                except Exception as e:
                    errors.append(f"Row {i}: {getattr(e, 'message', e)}")
        else:
            raise ValidationFailed("Import kind must be inventory, tally, assets, parts or users")
        return {"created": created, "updated": updated, "errors": errors}
