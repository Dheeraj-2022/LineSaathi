# Integrations

LineSaathi sits on top of the plant's existing systems. Firestore holds the workflow record. Systems of record are updated
by the write gate **after** a change is validated and committed.

| Integration | Interface | MVP implementation | Status |
|---|---|---|---|
| ERP purchase orders | `adapters/base.py: ErpAdapter.submit_purchase_order(org_id, pr)` | `DevErpAdapter` | **Development adapter.** It contacts no external system and returns a deterministic `ERP-PO-…` reference with `simulated: true`. The UI shows "dev adapter" |
| CMMS work orders | `CmmsAdapter.sync_work_order(org_id, wo)` | `DevCmmsAdapter` | **Development adapter.** Called on execute and close |
| Tally / Excel stock | `TallyCsvAdapter.parse(text)` | Real parser | Imports Tally stock-summary CSV (Item Code / Closing Quantity / Godown) through `POST /api/import/tally` |
| Google Chat | `adapters/google_chat.py` | Incoming-webhook card | Real HTTP call **when configured**. It has not been exercised against a live Chat space |
| BigQuery | `services/audit.py: publish_sinks` | `insert_rows_json` | Real call **when configured**. Needs `pip install google-cloud-bigquery` |

## Connecting a real ERP (example)

```python
# backend/app/adapters/my_erp.py
from app.adapters.base import AdapterResult, ErpAdapter
import httpx

class SapB1Adapter(ErpAdapter):
    system = "sap-b1"
    def submit_purchase_order(self, org_id, pr):
        r = httpx.post(URL, json={...pr fields...}, headers=..., timeout=10)
        ok = r.status_code < 300
        return AdapterResult(ok, r.json().get("DocNum") if ok else None, self.system, False, r.text[:200], now_iso())

# at startup (main.py lifespan):  from app.adapters.base import set_erp; set_erp(SapB1Adapter())
```

If the adapter fails, the work order moves to `EXECUTION_FAILED` with the adapter's message, and the event is audited. The
purchase request stays authorised in Firestore, so a retry cannot double-approve. Also set the matching
`integration_configs` document's `mode` to `live` so the UI shows it as a live integration.
