"""Document store abstraction.

Two implementations share one interface so the whole application (and the test
suite) runs identically on either:

* ``FirestoreStore`` - Google Cloud Firestore (production / emulator).
* ``LocalStore``     - in-process store persisted to a JSON file. It is a
  *development fallback* for machines without GCP credentials, not a mock:
  it implements the same transactional semantics (read-your-snapshot, buffered
  writes committed atomically under a lock).

Transactions follow Firestore rules: all reads must happen before writes.
Collections listed in ``APPEND_ONLY`` reject update/delete/overwrite at this
layer, which makes the audit trail append-only for all application code.
"""
from __future__ import annotations

import copy
import json
import logging
import os
import threading
import time
from abc import ABC, abstractmethod
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable, Iterable, TypeVar

T = TypeVar("T")
Filter = tuple[str, str, Any]
log = logging.getLogger("linesaathi.store")

APPEND_ONLY = frozenset({"audit_events", "approval_decisions", "transcript_entries", "tool_executions"})


class StoreError(Exception):
    pass


class AppendOnlyViolation(StoreError):
    pass


class AlreadyExists(StoreError):
    pass


class NotFoundInStore(StoreError):
    pass


def _guard_mutation(collection: str, op: str) -> None:
    if collection in APPEND_ONLY:
        raise AppendOnlyViolation(f"'{collection}' is append-only; {op} is not permitted")


def _get_field(doc: dict, path: str) -> Any:
    cur: Any = doc
    for part in path.split("."):
        if not isinstance(cur, dict):
            return None
        cur = cur.get(part)
    return cur


def _sort_limit(docs: list[dict], order_by: str | None, desc: bool, limit: int | None) -> list[dict]:
    if order_by:
        docs.sort(key=lambda d: (_get_field(d, order_by) is None, _get_field(d, order_by) or ""), reverse=desc)
    return docs[:limit] if limit else docs


def _match(doc: dict, filters: Iterable[Filter]) -> bool:
    for field, op, value in filters:
        v = _get_field(doc, field)
        if op == "==":
            ok = v == value
        elif op == "!=":
            ok = v != value
        elif op == "in":
            ok = v in value
        elif op == "not-in":
            ok = v not in value
        elif op == "array_contains":
            ok = isinstance(v, list) and value in v
        elif op == "array_contains_any":
            ok = isinstance(v, list) and any(x in v for x in value)
        elif op in (">", ">=", "<", "<="):
            if v is None:
                ok = False
            else:
                ok = {">": v > value, ">=": v >= value, "<": v < value, "<=": v <= value}[op]
        else:
            raise StoreError(f"Unsupported operator {op}")
        if not ok:
            return False
    return True


class Txn(ABC):
    @abstractmethod
    def get(self, collection: str, doc_id: str) -> dict | None: ...

    @abstractmethod
    def query(self, collection: str, filters: list[Filter] | None = None, order_by: str | None = None,
              desc: bool = False, limit: int | None = None) -> list[dict]: ...

    @abstractmethod
    def create(self, collection: str, doc_id: str, data: dict) -> None: ...

    @abstractmethod
    def set(self, collection: str, doc_id: str, data: dict) -> None: ...

    @abstractmethod
    def update(self, collection: str, doc_id: str, patch: dict) -> None: ...


class DocumentStore(ABC):
    backend_name: str = "abstract"

    @abstractmethod
    def get(self, collection: str, doc_id: str) -> dict | None: ...

    @abstractmethod
    def query(self, collection: str, filters: list[Filter] | None = None, order_by: str | None = None,
              desc: bool = False, limit: int | None = None) -> list[dict]: ...

    @abstractmethod
    def create(self, collection: str, doc_id: str, data: dict) -> None: ...

    @abstractmethod
    def set(self, collection: str, doc_id: str, data: dict) -> None: ...

    @abstractmethod
    def update(self, collection: str, doc_id: str, patch: dict) -> None: ...

    @abstractmethod
    def delete(self, collection: str, doc_id: str) -> None: ...

    @abstractmethod
    def transaction(self, fn: Callable[[Txn], T]) -> T: ...

    @abstractmethod
    def is_empty(self) -> bool: ...


# --------------------------------------------------------------------------- local
class _LocalTxn(Txn):
    def __init__(self, store: "LocalStore"):
        self._s = store
        self._writes: list[tuple[str, str, str, dict]] = []

    def get(self, collection, doc_id):
        if self._writes:
            raise StoreError("Transaction reads must happen before writes")
        return self._s._get_nolock(collection, doc_id)

    def query(self, collection, filters=None, order_by=None, desc=False, limit=None):
        if self._writes:
            raise StoreError("Transaction reads must happen before writes")
        return self._s._query_nolock(collection, filters, order_by, desc, limit)

    def create(self, collection, doc_id, data):
        self._writes.append(("create", collection, doc_id, copy.deepcopy(data)))

    def set(self, collection, doc_id, data):
        if self._s._get_nolock(collection, doc_id) is not None:
            _guard_mutation(collection, "overwrite")
        self._writes.append(("set", collection, doc_id, copy.deepcopy(data)))

    def update(self, collection, doc_id, patch):
        _guard_mutation(collection, "update")
        self._writes.append(("update", collection, doc_id, copy.deepcopy(patch)))


class LocalStore(DocumentStore):
    backend_name = "local"

    def __init__(self, path: str | None = None):
        self._path = Path(path) if path else None
        self._data: dict[str, dict[str, dict]] = {}
        self._lock = threading.RLock()
        self._deferred = False
        if self._path and self._path.exists():
            self._data = json.loads(self._path.read_text(encoding="utf-8"))

    # -- internals (caller holds lock)
    def _get_nolock(self, collection, doc_id):
        doc = self._data.get(collection, {}).get(doc_id)
        return copy.deepcopy(doc) if doc is not None else None

    def _query_nolock(self, collection, filters, order_by, desc, limit):
        docs = [d for d in self._data.get(collection, {}).values() if _match(d, filters or [])]
        return copy.deepcopy(_sort_limit(docs, order_by, desc, limit))

    def _apply(self, op, collection, doc_id, data):
        coll = self._data.setdefault(collection, {})
        if op == "create":
            if doc_id in coll:
                raise AlreadyExists(f"{collection}/{doc_id} already exists")
            coll[doc_id] = {**data, "id": doc_id}
        elif op == "set":
            if doc_id in coll:
                _guard_mutation(collection, "overwrite")
            coll[doc_id] = {**data, "id": doc_id}
        elif op == "update":
            if doc_id not in coll:
                raise NotFoundInStore(f"{collection}/{doc_id} not found")
            doc = coll[doc_id]
            for k, v in data.items():
                if "." in k:
                    cur = doc
                    parts = k.split(".")
                    for p in parts[:-1]:
                        cur = cur.setdefault(p, {})
                    cur[parts[-1]] = v
                else:
                    doc[k] = v

    def _persist(self):
        if not self._path or self._deferred:
            return
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._data, ensure_ascii=False), encoding="utf-8")
        # Windows: editors, indexers and antivirus briefly lock files; retry the atomic swap
        for attempt in range(20):
            try:
                os.replace(tmp, self._path)
                return
            except PermissionError:
                if attempt == 19:
                    raise
                time.sleep(0.05 * (attempt + 1))

    @contextmanager
    def deferred(self):
        """Batch many writes (e.g. seeding) into a single persist."""
        with self._lock:
            self._deferred = True
            try:
                yield self
            finally:
                self._deferred = False
                self._persist()

    # -- public API
    def get(self, collection, doc_id):
        with self._lock:
            return self._get_nolock(collection, doc_id)

    def query(self, collection, filters=None, order_by=None, desc=False, limit=None):
        with self._lock:
            return self._query_nolock(collection, filters, order_by, desc, limit)

    def create(self, collection, doc_id, data):
        with self._lock:
            self._apply("create", collection, doc_id, copy.deepcopy(data))
            self._persist()

    def set(self, collection, doc_id, data):
        with self._lock:
            self._apply("set", collection, doc_id, copy.deepcopy(data))
            self._persist()

    def update(self, collection, doc_id, patch):
        _guard_mutation(collection, "update")
        with self._lock:
            self._apply("update", collection, doc_id, copy.deepcopy(patch))
            self._persist()

    def delete(self, collection, doc_id):
        _guard_mutation(collection, "delete")
        with self._lock:
            self._data.get(collection, {}).pop(doc_id, None)
            self._persist()

    def transaction(self, fn):
        with self._lock:
            txn = _LocalTxn(self)
            result = fn(txn)
            # atomic, all or nothing: keep the previous version of each touched document only. (Deep-copying the
            # whole store per transaction made bulk loads quadratic: ingesting 8 OEM manuals took >10 minutes.)
            undo: list[tuple[str, str, dict | None]] = []
            touched: set[tuple[str, str]] = set()
            try:
                for op, coll, doc_id, data in txn._writes:
                    if (coll, doc_id) not in touched:
                        touched.add((coll, doc_id))
                        prev = self._data.get(coll, {}).get(doc_id)
                        undo.append((coll, doc_id, copy.deepcopy(prev) if prev is not None else None))
                    self._apply(op, coll, doc_id, data)
            except Exception:
                for coll, doc_id, prev in reversed(undo):
                    if prev is None:
                        self._data.get(coll, {}).pop(doc_id, None)
                    else:
                        self._data.setdefault(coll, {})[doc_id] = prev
                raise
            self._persist()
            return result

    def is_empty(self):
        with self._lock:
            return not self._data.get("organizations")

    def reset(self):
        with self._lock:
            self._data = {}
            self._persist()


# ----------------------------------------------------------------------- firestore
class _FirestoreTxn(Txn):
    def __init__(self, store: "FirestoreStore", txn):
        self._s = store
        self._t = txn

    def get(self, collection, doc_id):
        snap = self._s._client.collection(collection).document(doc_id).get(transaction=self._t)
        return {**snap.to_dict(), "id": snap.id} if snap.exists else None

    def query(self, collection, filters=None, order_by=None, desc=False, limit=None):
        return self._s._run_query(collection, filters, order_by, desc, limit, transaction=self._t)

    def create(self, collection, doc_id, data):
        self._t.create(self._s._client.collection(collection).document(doc_id), {**data, "id": doc_id})

    def set(self, collection, doc_id, data):
        if collection in APPEND_ONLY:
            raise AppendOnlyViolation(f"'{collection}' is append-only; use create")
        self._t.set(self._s._client.collection(collection).document(doc_id), {**data, "id": doc_id})

    def update(self, collection, doc_id, patch):
        _guard_mutation(collection, "update")
        self._t.update(self._s._client.collection(collection).document(doc_id), patch)


class FirestoreStore(DocumentStore):
    backend_name = "firestore"

    def __init__(self, project: str | None, database: str = "(default)"):
        from google.cloud import firestore  # imported lazily so local dev needs no GCP libs at import time

        self._fs = firestore
        self._client = firestore.Client(project=project, database=database)

    def _build_query(self, collection, filters, order_by, desc, limit):
        from google.cloud.firestore_v1.base_query import FieldFilter

        q = self._client.collection(collection)
        for field, op, value in filters or []:
            q = q.where(filter=FieldFilter(field, op, value))
        if order_by:
            q = q.order_by(order_by, direction=self._fs.Query.DESCENDING if desc else self._fs.Query.ASCENDING)
        if limit:
            q = q.limit(limit)
        return q

    def get(self, collection, doc_id):
        snap = self._client.collection(collection).document(doc_id).get()
        return {**snap.to_dict(), "id": snap.id} if snap.exists else None

    def _run_query(self, collection, filters, order_by, desc, limit, transaction=None):
        from google.api_core.exceptions import FailedPrecondition

        def run(ob, d, lim):
            return [{**s.to_dict(), "id": s.id} for s in self._build_query(collection, filters, ob, d, lim).stream(transaction=transaction)]

        try:
            return run(order_by, desc, limit)
        except FailedPrecondition as e:
            # A composite index is missing or still building. Equality filters alone need no composite index, so
            # fetch without the ordering and sort here: slower, but the page works instead of returning a 500.
            if not order_by or "index" not in str(e).lower():
                raise
            log.warning("Firestore index missing for %s %s order_by=%s %s; sorting in memory. Add it to "
                        "firestore.indexes.json and run deploy/firestore_indexes.sh. Firestore said: %s",
                        collection, [(f, op) for f, op, _ in filters or []], order_by, "desc" if desc else "asc", e)
            return _sort_limit(run(None, False, None), order_by, desc, limit)

    def query(self, collection, filters=None, order_by=None, desc=False, limit=None):
        return self._run_query(collection, filters, order_by, desc, limit)

    def create(self, collection, doc_id, data):
        from google.api_core.exceptions import AlreadyExists as GAE

        try:
            self._client.collection(collection).document(doc_id).create({**data, "id": doc_id})
        except GAE as e:
            raise AlreadyExists(str(e)) from e

    def set(self, collection, doc_id, data):
        if collection in APPEND_ONLY:
            raise AppendOnlyViolation(f"'{collection}' is append-only; use create")
        self._client.collection(collection).document(doc_id).set({**data, "id": doc_id})

    def update(self, collection, doc_id, patch):
        _guard_mutation(collection, "update")
        self._client.collection(collection).document(doc_id).update(patch)

    def delete(self, collection, doc_id):
        _guard_mutation(collection, "delete")
        self._client.collection(collection).document(doc_id).delete()

    def transaction(self, fn):
        firestore = self._fs

        @firestore.transactional
        def run(t):
            return fn(_FirestoreTxn(self, t))

        return run(self._client.transaction())

    def is_empty(self):
        return not list(self._client.collection("organizations").limit(1).stream())


_store: DocumentStore | None = None


def get_store() -> DocumentStore:
    global _store
    if _store is None:
        from app.config import get_settings

        s = get_settings()
        if s.store_backend == "firestore":
            _store = FirestoreStore(s.firestore_project, s.firestore_database)
        else:
            _store = LocalStore(s.local_store_path if s.env != "test" else None)
    return _store


def set_store(store: DocumentStore) -> None:
    global _store
    _store = store
