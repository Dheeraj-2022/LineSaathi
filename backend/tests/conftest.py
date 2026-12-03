from __future__ import annotations

import copy
import os

os.environ["ENV"] = "test"
os.environ["STORE_BACKEND"] = "local"
os.environ["GEMINI_API_KEY"] = ""
os.environ["GEMINI_USE_VERTEX"] = "false"  # tests never call a real model, whatever backend/.env says
os.environ["SEED_ON_STARTUP"] = "false"
os.environ["GOOGLE_CHAT_WEBHOOK_URL"] = ""

import pytest  # noqa: E402

from app.core.context import Tenant, actor_from_user  # noqa: E402
from app.db.store import LocalStore, set_store  # noqa: E402
from app.seed.seed_data import ORG, seed  # noqa: E402
from app.services.gate import WriteGate  # noqa: E402

_SEEDED: dict | None = None


def _seeded_data() -> dict:
    global _SEEDED
    if _SEEDED is None:
        s = LocalStore(None)
        seed(s)
        _SEEDED = copy.deepcopy(s._data)
    return copy.deepcopy(_SEEDED)


@pytest.fixture
def store() -> LocalStore:
    s = LocalStore(None)
    s._data = _seeded_data()
    set_store(s)
    return s


@pytest.fixture
def gate(store) -> WriteGate:
    return WriteGate(store)


@pytest.fixture
def tenant(store) -> Tenant:
    return Tenant(store, ORG)


@pytest.fixture
def actor(store):
    def make(user_id: str):
        u = store.get("users", user_id)
        return actor_from_user(u, store.get("organizations", u["org_id"]))

    return make


@pytest.fixture
def client(store):
    from fastapi.testclient import TestClient

    from app.main import create_app

    with TestClient(create_app()) as c:
        yield c


@pytest.fixture
def login(client):
    def do(email: str, password: str = "LineSaathi@2026") -> dict:
        r = client.post("/api/auth/login", json={"email": email, "password": password})
        assert r.status_code == 200, r.text
        return {"Authorization": f"Bearer {r.json()['token']}"}

    return do
