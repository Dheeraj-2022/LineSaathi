"""End-to-end workflow through the deterministic write gate (the spec's demo scenario)."""
from __future__ import annotations

import pytest

from app.core.errors import Conflict, Forbidden, InvalidTransition, LimitExceeded, ValidationFailed
from app.services import knowledge
from app.services.audit import verify_chain


def _open_pr250(gate, actor):
    return gate.open_work_order(actor("usr_ravi"), asset_id="ast_pr250", symptoms="pressure drop, press stopped",
                                reported_text="Line 3 ka press band, pressure drop. Last month jaisa.", language="hi")["work_order"]


def test_demo_scenario_end_to_end(gate, tenant, actor, store):
    ravi, anand = actor("usr_ravi"), actor("usr_anand")
    wo = _open_pr250(gate, actor)
    assert wo["number"] == "WO-1042" and wo["state"] == "ASSET_IDENTIFIED"

    hist = knowledge.asset_history(tenant, "ast_pr250")
    assert hist["records"][0]["date"].startswith("2026-10-14")
    assert hist["records"][0]["parts"][0]["part_number"] == "SK-250"
    gate.record_history_retrieved(ravi, wo["id"], [r["id"] for r in hist["records"]])

    diag = knowledge.diagnosis_candidates(tenant, store.get("assets", "ast_pr250"), "pressure drop")
    top = diag["candidates"][0]
    assert top["cause_code"] == "HYD-SEAL-LEAK" and top["parts"][0]["part_number"] == "SK-250"
    gate.record_diagnosis(ravi, wo["id"], cause_code=top["cause_code"], recommended_action=top["recommended_action"], part_numbers=["SK-250"])

    inv = gate.record_inventory_check(ravi, wo["id"], "SK-250", 1)["inventory"]
    assert inv["available"] == 0 and not inv["sufficient"]

    # reservation is impossible with zero stock
    with pytest.raises(ValidationFailed):
        gate.create_proposal(ravi, wo["id"], "reserve_part", {"part_number": "SK-250", "quantity": 1})

    prop = gate.create_proposal(ravi, wo["id"], "purchase_request", {"part_number": "SK-250", "quantity": 1}, language="hi")["proposal"]
    assert prop["payload"]["amount"] == 18000  # computed by the backend from the supplier catalogue
    assert prop["payload"]["approver"]["user_id"] == "usr_anand"  # supervisor limit 10,000 < 18,000
    assert "S, K, do, paanch, zero" in prop["readback"]

    res = gate.confirm_proposal(ravi, prop["id"], utterance="haan", channel="voice")
    assert res["result"] == "approval_requested"
    approval = res["approval"]
    assert store.get("work_orders", wo["id"])["state"] == "APPROVAL_PENDING"
    assert not store.query("purchase_requests", [("work_order_id", "==", wo["id"])])  # nothing committed before approval

    # Suresh (₹10,000 limit) cannot approve ₹18,000
    with pytest.raises(LimitExceeded):
        gate.decide_approval(actor("usr_suresh"), approval["id"], decision="approve")

    out = gate.decide_approval(anand, approval["id"], decision="approve")
    pr = out["purchase_request"]
    assert pr["number"] == "PR-311" and pr["status"] == "ordered" and pr["approved_by_name"] == "Anand Kulkarni"
    assert store.get("work_orders", wo["id"])["state"] == "RESTART_PENDING"

    # duplicate approval is idempotent / rejected, never a second PR
    again = gate.decide_approval(anand, approval["id"], decision="approve")
    assert again.get("idempotent_replay")
    assert len(store.query("purchase_requests", [("work_order_id", "==", wo["id"])])) == 1

    rp = gate.create_proposal(ravi, wo["id"], "record_restart", {"restart_ok": True, "cause_code": "HYD-SEAL-LEAK",
                                                                 "action_taken": "Replaced seal kit SK-250",
                                                                 "parts_consumed": [{"part_number": "SK-250", "quantity": 1}]})["proposal"]
    final = gate.confirm_proposal(ravi, rp["id"], utterance="haan, chalu ho gaya")
    closed = store.get("work_orders", wo["id"])
    assert closed["state"] == "CLOSED", final
    assert closed["summary"]["cause"] == "Hydraulic seal leak"
    assert closed["summary"]["parts"] == "SK-250 x1 via PR-311"
    assert closed["downtime_minutes"] is not None
    assert store.get("assets", "ast_pr250")["status"] == "running"
    # new history record available for the next breakdown
    assert knowledge.asset_history(tenant, "ast_pr250")["records"][0]["work_order_number"] == "WO-1042"

    actions = [e["action"] for e in store.query("audit_events", [("work_order_id", "==", wo["id"])], order_by="seq")]
    for a in ["workorder.reported", "workorder.diagnosis_proposed", "proposal.confirmed", "approval.requested", "approval.approved",
              "purchase_request.created", "purchase_request.submitted", "workorder.restart_verified", "workorder.closed"]:
        assert a in actions
    assert verify_chain(store, "org_demo")["valid"]


def test_rejection_leaves_work_order_open(gate, actor, store):
    ravi, anand = actor("usr_ravi"), actor("usr_anand")
    wo = _open_pr250(gate, actor)
    p = gate.create_proposal(ravi, wo["id"], "purchase_request", {"part_number": "SK-250", "quantity": 1})["proposal"]
    appr = gate.confirm_proposal(ravi, p["id"], utterance="haan")["approval"]
    with pytest.raises(ValidationFailed):
        gate.decide_approval(anand, appr["id"], decision="reject", reason="")
    gate.decide_approval(anand, appr["id"], decision="reject", reason="Use OEM kit, 10 day lead time acceptable")
    w = store.get("work_orders", wo["id"])
    assert w["state"] == "REJECTED" and w["closed_at"] is None
    assert not store.query("purchase_requests", [("work_order_id", "==", wo["id"])])
    # technician can re-plan with the cheaper OEM supplier
    p2 = gate.create_proposal(ravi, wo["id"], "purchase_request", {"part_number": "SK-250", "quantity": 1, "supplier": "OEM"})["proposal"]
    assert p2["payload"]["amount"] == 14500


def test_reservation_path_and_close(gate, actor, store):
    ravi = actor("usr_ravi")
    wo = gate.open_work_order(ravi, asset_id="ast_cv03", symptoms="conveyor noise and vibration")["work_order"]
    p = gate.create_proposal(ravi, wo["id"], "reserve_part", {"part_number": "BRG-6205", "quantity": 2})["proposal"]
    assert not p["requires_approval"]
    gate.confirm_proposal(ravi, p["id"], utterance="yes")
    inv = store.get("inventory", "inv_brg6205")
    assert inv["reserved"] == 2 and inv["on_hand"] == 12
    # cannot consume more than was reserved
    with pytest.raises(ValidationFailed):
        gate.restart_direct(ravi, wo["id"], {"restart_ok": True, "cause_code": "BRG-WEAR", "action_taken": "Replaced bearings",
                                             "parts_consumed": [{"part_number": "BRG-6205", "quantity": 3}]})
    gate.restart_direct(ravi, wo["id"], {"restart_ok": True, "cause_code": "BRG-WEAR", "action_taken": "Replaced bearings",
                                         "parts_consumed": [{"part_number": "BRG-6205", "quantity": 1}]})
    inv = store.get("inventory", "inv_brg6205")
    assert inv["on_hand"] == 11 and inv["reserved"] == 0  # one consumed, one released
    assert store.get("work_orders", wo["id"])["state"] == "CLOSED"


def test_cannot_close_without_restart(gate, actor):
    ravi = actor("usr_ravi")
    wo = _open_pr250(gate, actor)
    with pytest.raises(ValidationFailed):
        gate.close_work_order(ravi, wo["id"])


def test_failed_restart_keeps_open(gate, actor, store):
    ravi = actor("usr_ravi")
    wo = gate.open_work_order(ravi, asset_id="ast_cv03", symptoms="belt slipping")["work_order"]
    p = gate.create_proposal(ravi, wo["id"], "reserve_part", {"part_number": "BLT-C30", "quantity": 1})["proposal"]
    gate.confirm_proposal(ravi, p["id"], utterance="haan")
    gate.restart_direct(ravi, wo["id"], {"restart_ok": False, "notes": "Still slipping"})
    assert store.get("work_orders", wo["id"])["state"] == "RESTART_FAILED"


def test_unknown_part_and_incompatible_part_rejected(gate, actor):
    ravi = actor("usr_ravi")
    wo = _open_pr250(gate, actor)
    with pytest.raises(ValidationFailed):
        gate.create_proposal(ravi, wo["id"], "purchase_request", {"part_number": "SK-999", "quantity": 1})
    with pytest.raises(ValidationFailed):
        gate.create_proposal(ravi, wo["id"], "reserve_part", {"part_number": "BRG-6205", "quantity": 1})  # not on PR-250 BOM
    with pytest.raises(ValidationFailed):
        gate.record_diagnosis(ravi, wo["id"], cause_code="MADE-UP", recommended_action="x", part_numbers=[])
    with pytest.raises(ValidationFailed):
        gate.create_proposal(ravi, wo["id"], "purchase_request", {"part_number": "SK-250", "quantity": 0})


def test_role_permissions(gate, actor):
    wo = _open_pr250(gate, actor)
    with pytest.raises(Forbidden):  # Ravi may not cancel; supervisors and the maintenance head may
        gate.cancel_work_order(actor("usr_ravi"), wo["id"], "not mine")
    with pytest.raises(Forbidden):  # Lakshmi works on lines 1-2, PR-250 is on line 3
        gate.create_proposal(actor("usr_lakshmi"), wo["id"], "purchase_request", {"part_number": "SK-250"})
    with pytest.raises(Forbidden):  # Kavya supervises lines 1-2
        gate.cancel_work_order(actor("usr_kavya"), wo["id"], "not mine")


def test_head_and_admin_can_report_and_work_a_breakdown(gate, actor):
    anand, priya = actor("usr_anand"), actor("usr_priya")
    wo = gate.open_work_order(anand, asset_id="ast_pr250", symptoms="test breakdown")["work_order"]
    assert wo["reported_by"] == "usr_anand"
    p = gate.create_proposal(priya, wo["id"], "purchase_request", {"part_number": "SK-250", "quantity": 1})["proposal"]
    assert p["work_order_id"] == wo["id"]


def test_no_self_approval(gate, actor, store):
    suresh = actor("usr_suresh")
    wo = gate.open_work_order(suresh, asset_id="ast_cv03", symptoms="gear motor burnt")["work_order"]
    p = gate.create_proposal(suresh, wo["id"], "purchase_request", {"part_number": "GM-03", "quantity": 1})["proposal"]
    appr = gate.confirm_proposal(suresh, p["id"], utterance="yes")["approval"]
    with pytest.raises(Forbidden):
        gate.decide_approval(suresh, appr["id"], decision="approve")


def test_duplicate_confirmation_is_idempotent(gate, actor, store):
    ravi = actor("usr_ravi")
    wo = gate.open_work_order(ravi, asset_id="ast_cv03", symptoms="conveyor noise")["work_order"]
    p = gate.create_proposal(ravi, wo["id"], "reserve_part", {"part_number": "BRG-6205", "quantity": 1})["proposal"]
    a = gate.confirm_proposal(ravi, p["id"], utterance="haan")
    b = gate.confirm_proposal(ravi, p["id"], utterance="haan")
    assert b.get("idempotent_replay") and a["reservation"]["id"] == b["reservation"]["id"]
    assert store.get("inventory", "inv_brg6205")["reserved"] == 1
    assert len(store.query("reservations", [("work_order_id", "==", wo["id"])])) == 1


def test_duplicate_report_reuses_open_work_order(gate, actor):
    a = _open_pr250(gate, actor)
    b = gate.open_work_order(actor("usr_ravi"), asset_id="ast_pr250", symptoms="pressure drop again")
    assert b["existing"] and b["work_order"]["id"] == a["id"]


def test_purchase_blocked_when_stock_available(gate, actor):
    ravi = actor("usr_ravi")
    wo = gate.open_work_order(ravi, asset_id="ast_cv03", symptoms="noise")["work_order"]
    with pytest.raises(ValidationFailed) as e:
        gate.create_proposal(ravi, wo["id"], "purchase_request", {"part_number": "BRG-6205", "quantity": 1})
    assert e.value.code == "stock_available"


def test_stock_mismatch_flags_and_blocks_reservation(gate, actor, store):
    ravi = actor("usr_ravi")
    wo = gate.open_work_order(ravi, asset_id="ast_pr250", symptoms="oil filter alarm")["work_order"]
    r = gate.report_stock_mismatch(ravi, part_number="HF-10", physical_count=0, wo_id=wo["id"], note="bin khaali")
    assert r["mismatch"]
    with pytest.raises(ValidationFailed):
        gate.create_proposal(ravi, wo["id"], "reserve_part", {"part_number": "HF-10", "quantity": 1})
    # purchase is now allowed because physical stock is zero; ₹2,400 still above technician limit (0)
    p = gate.create_proposal(ravi, wo["id"], "purchase_request", {"part_number": "HF-10", "quantity": 1})["proposal"]
    assert p["payload"]["approver"]["user_id"] == "usr_suresh"  # within supervisor limit
    gate.resolve_stock_count(actor("usr_suresh"), inventory_id="inv_hf10", counted_quantity=0)
    assert store.get("inventory", "inv_hf10")["mismatch_flag"] is False


def test_invalid_state_transition(gate, actor, store):
    ravi = actor("usr_ravi")
    wo = _open_pr250(gate, actor)
    p = gate.create_proposal(ravi, wo["id"], "purchase_request", {"part_number": "SK-250"})["proposal"]
    gate.confirm_proposal(ravi, p["id"], utterance="haan")
    with pytest.raises(Conflict):  # cannot propose while approval pending
        gate.create_proposal(ravi, wo["id"], "purchase_request", {"part_number": "SK-250"})
    with pytest.raises((InvalidTransition, ValidationFailed, Conflict)):  # restart while approval pending
        gate.restart_direct(ravi, wo["id"], {"restart_ok": True, "cause_code": "HYD-SEAL-LEAK", "action_taken": "x y z",
                                             "parts_consumed": []})
