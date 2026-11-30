"""Integration adapter interfaces.

LineSaathi is an *overlay*: the plant's systems of record (CMMS, ERP, Tally,
stores) stay authoritative. The write gate calls these interfaces after it has
validated and committed the change in Firestore.

MVP status (honest labelling - see docs/INTEGRATIONS.md):
* ``DevErpAdapter`` / ``DevCmmsAdapter`` are development adapters. They do not
  talk to any external system; they return deterministic references so the
  workflow can be demonstrated end to end. Their responses carry
  ``"simulated": True`` and the UI shows "Dev adapter".
* ``TallyCsvAdapter`` genuinely parses Tally / Excel stock-summary CSV exports.
"""
from __future__ import annotations

import csv
import io
from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.core.util import now_iso, stable_hash


@dataclass
class AdapterResult:
    ok: bool
    reference: str | None
    system: str
    simulated: bool
    message: str
    at: str

    def as_dict(self) -> dict:
        return self.__dict__.copy()


class ErpAdapter(ABC):
    system = "erp"

    @abstractmethod
    def submit_purchase_order(self, org_id: str, pr: dict) -> AdapterResult: ...


class CmmsAdapter(ABC):
    system = "cmms"

    @abstractmethod
    def sync_work_order(self, org_id: str, work_order: dict) -> AdapterResult: ...


class DevErpAdapter(ErpAdapter):
    system = "erp-dev"

    def submit_purchase_order(self, org_id, pr):
        ref = "ERP-PO-" + stable_hash(org_id, pr["number"])[:8].upper()
        return AdapterResult(True, ref, self.system, True,
                             f"Development ERP adapter accepted {pr['number']} (no external system contacted)", now_iso())


class DevCmmsAdapter(CmmsAdapter):
    system = "cmms-dev"

    def sync_work_order(self, org_id, work_order):
        ref = "CMMS-" + work_order["number"]
        return AdapterResult(True, ref, self.system, True,
                             f"Development CMMS adapter recorded {work_order['number']} state {work_order['state']} (no external system contacted)",
                             now_iso())


class TallyCsvAdapter:
    """Parses a Tally 'Stock Summary' / Excel export: columns part_number, quantity[, location]."""

    system = "tally-csv"
    PART_KEYS = ("part_number", "item code", "item_code", "part no", "stock item", "name of item")
    QTY_KEYS = ("quantity", "closing quantity", "qty", "closing_qty", "on_hand")
    LOC_KEYS = ("location", "godown", "store_location", "bin")

    @staticmethod
    def _pick(row: dict, keys: tuple[str, ...]) -> str | None:
        lowered = {k.strip().lower(): v for k, v in row.items() if k}
        for k in keys:
            if k in lowered and str(lowered[k]).strip():
                return str(lowered[k]).strip()
        return None

    def parse(self, text: str) -> list[dict]:
        rows = []
        for i, row in enumerate(csv.DictReader(io.StringIO(text)), start=2):
            part = self._pick(row, self.PART_KEYS)
            qty = self._pick(row, self.QTY_KEYS)
            if not part:
                raise ValueError(f"Row {i}: missing part number column")
            try:
                q = float(str(qty or "0").replace(",", "").split()[0])
            except ValueError as e:
                raise ValueError(f"Row {i}: quantity '{qty}' is not a number") from e
            rows.append({"part_number": part.upper(), "quantity": q, "location": self._pick(row, self.LOC_KEYS)})
        return rows


_erp: ErpAdapter = DevErpAdapter()
_cmms: CmmsAdapter = DevCmmsAdapter()


def get_erp() -> ErpAdapter:
    return _erp


def get_cmms() -> CmmsAdapter:
    return _cmms


def set_erp(adapter: ErpAdapter) -> None:
    global _erp
    _erp = adapter
