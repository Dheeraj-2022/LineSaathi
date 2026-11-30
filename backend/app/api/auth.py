from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.api.deps import current_actor, store_dep
from app.core.context import Actor
from app.core.errors import Unauthorized
from app.core.permissions import ROLE_LABELS, Role, permissions_for
from app.core.security import create_token, verify_password
from app.db.store import DocumentStore
from app.services.admin import register_organization

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginIn(BaseModel):
    email: str
    password: str


class RegisterIn(BaseModel):
    org_name: str = Field(min_length=3, max_length=120)
    admin_name: str = Field(min_length=2, max_length=80)
    email: str
    password: str = Field(min_length=8, max_length=128)
    phone: str | None = None


def public_user(u: dict, org: dict | None, actor: Actor | None = None) -> dict:
    return {
        "id": u["id"], "name": u["name"], "email": u["email"], "role": u["role"], "role_label": ROLE_LABELS[Role(u["role"])],
        "org_id": u["org_id"], "org_name": (org or {}).get("name"), "line_ids": u.get("line_ids", []), "factory_id": u.get("factory_id"),
        "preferred_language": u.get("preferred_language", "hi"), "approval_limit": actor.approval_limit if actor else u.get("approval_limit"),
        "permissions": permissions_for(u["role"]), "onboarding_complete": (org or {}).get("onboarding_complete", True),
    }


@router.post("/login")
def login(body: LoginIn, store: DocumentStore = Depends(store_dep)):
    rows = store.query("users", [("email", "==", body.email.strip().lower())], limit=1)
    if not rows or not rows[0].get("active", True) or not verify_password(body.password, rows[0]["password_hash"]):
        raise Unauthorized("Incorrect email or password")
    u = rows[0]
    org = store.get("organizations", u["org_id"])
    from app.core.context import actor_from_user

    return {"token": create_token(u), "user": public_user(u, org, actor_from_user(u, org))}


@router.post("/register", status_code=201)
def register(body: RegisterIn, store: DocumentStore = Depends(store_dep)):
    out = register_organization(store, org_name=body.org_name, admin_name=body.admin_name, email=body.email, password=body.password,
                                phone=body.phone)
    u = out["user"]
    return {"token": create_token(u), "user": public_user(u, out["org"])}


@router.get("/me")
def me(actor: Actor = Depends(current_actor), store: DocumentStore = Depends(store_dep)):
    u = store.get("users", actor.user_id)
    return public_user(u, store.get("organizations", actor.org_id), actor)
