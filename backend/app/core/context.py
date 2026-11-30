"""Authenticated actor + tenant-scoped data access.

Every tenant-owned record carries ``org_id``. ``Tenant`` is the only way services
read tenant data: ``get`` refuses documents from another organisation (reported
as *not found* so existence is not leaked) and ``list`` always filters by org.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from app.core.errors import Forbidden, NotFound
from app.core.permissions import DEFAULT_ROLE_LIMITS, ROLE_LABELS, Role, has_permission
from app.db.store import DocumentStore, Filter, Txn


@dataclass(frozen=True)
class Actor:
    user_id: str
    org_id: str
    role: str
    name: str
    approval_limit: float
    line_ids: tuple[str, ...] = field(default_factory=tuple)
    factory_id: str | None = None
    preferred_language: str = "hi"

    @property
    def role_label(self) -> str:
        return ROLE_LABELS[Role(self.role)]

    def can(self, permission: str) -> bool:
        return has_permission(self.role, permission)

    def require(self, permission: str) -> None:
        if not self.can(permission):
            raise Forbidden(f"Role '{self.role_label}' is not permitted to perform '{permission}'", code="permission_denied")

    def as_audit(self) -> dict:
        return {"actor_id": self.user_id, "actor_name": self.name, "actor_role": self.role}


def effective_limit(user: dict, org: dict | None) -> float:
    if user.get("approval_limit") is not None:
        return float(user["approval_limit"])
    limits = ((org or {}).get("settings") or {}).get("role_limits") or {}
    return float(limits.get(user["role"], DEFAULT_ROLE_LIMITS.get(user["role"], 0)))


def actor_from_user(user: dict, org: dict | None) -> Actor:
    return Actor(
        user_id=user["id"],
        org_id=user["org_id"],
        role=user["role"],
        name=user["name"],
        approval_limit=effective_limit(user, org),
        line_ids=tuple(user.get("line_ids") or []),
        factory_id=user.get("factory_id"),
        preferred_language=user.get("preferred_language") or "hi",
    )


class Tenant:
    def __init__(self, store: DocumentStore, org_id: str):
        self.store = store
        self.org_id = org_id

    def _check(self, doc: dict | None, collection: str, doc_id: str) -> dict:
        if doc is None or doc.get("org_id") != self.org_id:
            raise NotFound(f"{collection.rstrip('s').replace('_', ' ')} '{doc_id}' not found")
        return doc

    def get(self, collection: str, doc_id: str) -> dict:
        return self._check(self.store.get(collection, doc_id), collection, doc_id)

    def find(self, collection: str, doc_id: str) -> dict | None:
        doc = self.store.get(collection, doc_id)
        return doc if doc and doc.get("org_id") == self.org_id else None

    def list(self, collection: str, filters: list[Filter] | None = None, order_by: str | None = None,
             desc: bool = False, limit: int | None = None) -> list[dict]:
        return self.store.query(collection, [("org_id", "==", self.org_id), *(filters or [])], order_by, desc, limit)

    def first(self, collection: str, filters: list[Filter]) -> dict | None:
        rows = self.list(collection, filters, limit=1)
        return rows[0] if rows else None

    # txn helpers
    def tget(self, txn: Txn, collection: str, doc_id: str) -> dict:
        return self._check(txn.get(collection, doc_id), collection, doc_id)

    def tlist(self, txn: Txn, collection: str, filters: list[Filter] | None = None) -> list[dict]:
        return txn.query(collection, [("org_id", "==", self.org_id), *(filters or [])])


def ensure_same_org(actor: Actor, doc: dict) -> None:
    if doc.get("org_id") != actor.org_id:
        raise NotFound("Record not found")
