"""PDF success targets: >=90% of 20 scripted breakdowns end in the right state, zero wrong committed writes,
exact asset + part capture, 100% complete records for closed work orders."""
from __future__ import annotations

import pytest

from app.eval.scenarios import SCENARIOS, run_scenario


@pytest.mark.parametrize("sc", SCENARIOS, ids=[f"S{s.id:02d}" for s in SCENARIOS])
def test_scenario(sc):
    r = run_scenario(sc)
    assert r["passed"], {"checks": r["checks"], "errors": r["errors"], "conversation": r["conversation"]}
    assert r["checks"].get("no_wrong_writes", True)
    if r["final_state"] == "CLOSED":
        assert r["checks"]["complete_record"]
