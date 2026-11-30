from __future__ import annotations

from typing import Callable

from fastapi import Depends, Header, Query

from app.core.context import Actor, Tenant, actor_from_user
from app.core.errors import Unauthorized
from app.core.security import decode_token
from app.db.store import DocumentStore, get_store


def store_dep() -> DocumentStore:
    return get_store()


def actor_from_token(token: str, store: DocumentStore) -> Actor:
    claims = decode_token(token)
    user = store.get("users", claims["sub"])
    if not user or not user.get("active", True) or user.get("org_id") != claims.get("org"):
        raise Unauthorized("User is inactive or no longer exists")
    org = store.get("organizations", user["org_id"])
    return actor_from_user(user, org)


def current_actor(authorization: str | None = Header(default=None), store: DocumentStore = Depends(store_dep)) -> Actor:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise Unauthorized("Missing bearer token")
    return actor_from_token(authorization.split(" ", 1)[1], store)


def require(permission: str) -> Callable[..., Actor]:
    def dep(actor: Actor = Depends(current_actor)) -> Actor:
        actor.require(permission)
        return actor

    return dep


def tenant_dep(actor: Actor = Depends(current_actor), store: DocumentStore = Depends(store_dep)) -> Tenant:
    return Tenant(store, actor.org_id)


def idempotency_key(idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
                    key: str | None = Query(default=None, alias="idempotency_key")) -> str | None:
    return idempotency_key or key
