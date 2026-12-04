"""Append-only, hash-chained audit trail.

* Events are written inside the same transaction as the business change they
  describe, so a committed change always has its audit row (and vice versa).
* Each event stores ``prev_hash`` and ``hash`` - any later modification or
  deletion breaks the chain and is detected by ``verify_chain``.
* The store layer rejects update/delete on ``audit_events``; Firestore security
  rules deny all client writes (see firestore.rules).
* After commit, events are mirrored to Cloud Logging (structured stdout) and,
  when configured, BigQuery.
"""
from __future__ import annotations

import json
import logging

from app.config import get_settings
from app.core.context import Actor
from app.core.util import new_id, now_iso, stable_hash
from app.db.store import DocumentStore, Txn

log = logging.getLogger("linesaathi.audit")

SYSTEM_ACTOR = {"actor_id": "system", "actor_name": "LineSaathi write gate", "actor_role": "system"}
GENESIS = "0" * 64


def _event_hash(prev_hash: str, event: dict) -> str:
    body = {k: v for k, v in event.items() if k not in ("hash", "id")}
    return stable_hash(prev_hash, body)


class UnitOfWork:
    """Collects audit events during a gate transaction and writes them last."""

    def __init__(self, txn: Txn, org_id: str):
        self.txn = txn
        self.org_id = org_id
        self._counter_id = f"{org_id}:audit"
        head = txn.get("counters", self._counter_id) or {}
        self._seq = int(head.get("value", 0))
        self._last_hash = head.get("last_hash", GENESIS)
        self._head_exists = bool(head)
        self.events: list[dict] = []

    def audit(self, action: str, *, actor: Actor | None, entity_type: str, entity_id: str,
              summary: str, details: dict | None = None, work_order_id: str | None = None) -> dict:
        self._seq += 1
        event = {
            "org_id": self.org_id,
            "seq": self._seq,
            "at": now_iso(),
            **(actor.as_audit() if actor else SYSTEM_ACTOR),
            "action": action,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "work_order_id": work_order_id,
            "summary": summary,
            "details": details or {},
            "prev_hash": self._last_hash,
        }
        event["hash"] = _event_hash(self._last_hash, event)
        self._last_hash = event["hash"]
        event["id"] = f"{self.org_id}-{self._seq:08d}"
        self.events.append(event)
        return event

    def flush(self) -> None:
        if not self.events:
            return
        for ev in self.events:
            self.txn.create("audit_events", ev["id"], ev)
        head = {"org_id": self.org_id, "value": self._seq, "last_hash": self._last_hash}
        if self._head_exists:
            self.txn.update("counters", self._counter_id, head)
        else:
            self.txn.create("counters", self._counter_id, head)


def publish_sinks(events: list[dict]) -> None:
    """Mirror committed events to Cloud Logging (stdout JSON) and BigQuery when configured."""
    for ev in events:
        log.info(json.dumps({"severity": "NOTICE", "logName": "linesaathi-audit", "audit": ev}, ensure_ascii=False, default=str))
    table = get_settings().bigquery_audit_table
    if table and events:
        try:
            from google.cloud import bigquery  # optional dependency

            rows = [{**{k: v for k, v in e.items() if k != "details"}, "details": json.dumps(e["details"], default=str)} for e in events]
            errors = bigquery.Client().insert_rows_json(table, rows)
            if errors:
                log.error("BigQuery audit insert errors: %s", errors)
        except Exception:  # never break a committed write because the analytics mirror failed
            log.exception("BigQuery audit mirror failed (event is safely stored in Firestore)")


def verify_chain(store: DocumentStore, org_id: str) -> dict:
    # newest-first + reverse: the (org_id, seq DESC) index is the one the audit list already uses
    events = store.query("audit_events", [("org_id", "==", org_id)], order_by="seq", desc=True)[::-1]
    prev = GENESIS
    for i, ev in enumerate(events, start=1):
        if ev["seq"] != i:
            return {"valid": False, "checked": i - 1, "error": f"Sequence gap at {i} (found {ev['seq']})"}
        if ev["prev_hash"] != prev or _event_hash(prev, ev) != ev["hash"]:
            return {"valid": False, "checked": i - 1, "error": f"Hash mismatch at event #{ev['seq']}"}
        prev = ev["hash"]
    return {"valid": True, "checked": len(events), "head": prev}


def audit_standalone(store: DocumentStore, org_id: str, action: str, *, actor: Actor | None, entity_type: str,
                     entity_id: str, summary: str, details: dict | None = None, work_order_id: str | None = None) -> dict:
    """Append a single event in its own transaction (for admin operations)."""

    def body(txn: Txn):
        uow = UnitOfWork(txn, org_id)
        ev = uow.audit(action, actor=actor, entity_type=entity_type, entity_id=entity_id, summary=summary,
                       details=details, work_order_id=work_order_id)
        uow.flush()
        return [ev]

    events = store.transaction(body)
    publish_sinks(events)
    return events[0]


def new_record_id(prefix: str) -> str:
    return new_id(prefix)
