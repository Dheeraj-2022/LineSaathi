"""Work-order state machine. Only transitions listed here can ever be committed."""
from __future__ import annotations

from enum import Enum

from app.core.errors import InvalidTransition


class WOState(str, Enum):
    REPORTED = "REPORTED"
    ASSET_IDENTIFIED = "ASSET_IDENTIFIED"
    HISTORY_RETRIEVED = "HISTORY_RETRIEVED"
    DIAGNOSIS_PROPOSED = "DIAGNOSIS_PROPOSED"
    INVENTORY_CHECKED = "INVENTORY_CHECKED"
    ACTION_AWAITING_CONFIRMATION = "ACTION_AWAITING_CONFIRMATION"
    APPROVAL_PENDING = "APPROVAL_PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXECUTION_PENDING = "EXECUTION_PENDING"
    EXECUTED = "EXECUTED"
    RESTART_PENDING = "RESTART_PENDING"
    VERIFIED = "VERIFIED"
    CLOSED = "CLOSED"
    # exception states
    EXECUTION_FAILED = "EXECUTION_FAILED"
    RESTART_FAILED = "RESTART_FAILED"
    CANCELLED = "CANCELLED"


S = WOState

# States from which the technician can (re)start the diagnose -> act loop.
_REWORK = {S.DIAGNOSIS_PROPOSED, S.INVENTORY_CHECKED, S.ACTION_AWAITING_CONFIRMATION}

TRANSITIONS: dict[WOState, set[WOState]] = {
    S.REPORTED: {S.ASSET_IDENTIFIED, S.CANCELLED},
    # create_proposal performs its own grounded inventory check, so a proposal may follow identification directly
    S.ASSET_IDENTIFIED: {S.HISTORY_RETRIEVED, *_REWORK, S.RESTART_PENDING, S.CANCELLED},
    S.HISTORY_RETRIEVED: {S.HISTORY_RETRIEVED, *_REWORK, S.RESTART_PENDING, S.CANCELLED},
    S.DIAGNOSIS_PROPOSED: {*_REWORK, S.HISTORY_RETRIEVED, S.RESTART_PENDING, S.CANCELLED},
    S.INVENTORY_CHECKED: {*_REWORK, S.HISTORY_RETRIEVED, S.RESTART_PENDING, S.CANCELLED},
    S.ACTION_AWAITING_CONFIRMATION: {*_REWORK, S.APPROVAL_PENDING, S.EXECUTION_PENDING, S.RESTART_PENDING, S.CANCELLED},
    S.APPROVAL_PENDING: {S.APPROVED, S.REJECTED, S.CANCELLED},
    S.APPROVED: {S.EXECUTION_PENDING},
    # A rejection leaves the work order open: the technician can re-plan.
    S.REJECTED: {*_REWORK, S.HISTORY_RETRIEVED, S.RESTART_PENDING, S.CANCELLED},
    S.EXECUTION_PENDING: {S.EXECUTED, S.EXECUTION_FAILED},
    S.EXECUTION_FAILED: {S.EXECUTION_PENDING, *_REWORK, S.CANCELLED},
    S.EXECUTED: {S.RESTART_PENDING, *_REWORK},
    S.RESTART_PENDING: {S.VERIFIED, S.RESTART_FAILED, *_REWORK},
    S.RESTART_FAILED: {*_REWORK, S.HISTORY_RETRIEVED, S.RESTART_PENDING, S.CANCELLED},
    S.VERIFIED: {S.CLOSED},
    S.CLOSED: set(),
    S.CANCELLED: set(),
}

OPEN_STATES = {s for s in WOState if s not in (S.CLOSED, S.CANCELLED)}
TERMINAL_STATES = {S.CLOSED, S.CANCELLED}

STATE_LABELS = {
    S.REPORTED: "Reported",
    S.ASSET_IDENTIFIED: "Asset identified",
    S.HISTORY_RETRIEVED: "History retrieved",
    S.DIAGNOSIS_PROPOSED: "Diagnosis proposed",
    S.INVENTORY_CHECKED: "Inventory checked",
    S.ACTION_AWAITING_CONFIRMATION: "Awaiting technician confirmation",
    S.APPROVAL_PENDING: "Approval pending",
    S.APPROVED: "Approved",
    S.REJECTED: "Rejected - replan",
    S.EXECUTION_PENDING: "Executing",
    S.EXECUTED: "Executed",
    S.RESTART_PENDING: "Repair in progress - awaiting restart",
    S.VERIFIED: "Restart verified",
    S.CLOSED: "Closed",
    S.EXECUTION_FAILED: "Execution failed",
    S.RESTART_FAILED: "Restart failed",
    S.CANCELLED: "Cancelled",
}


def can_transition(current: str, target: str) -> bool:
    return WOState(target) in TRANSITIONS[WOState(current)]


def assert_transition(current: str, target: str) -> None:
    if not can_transition(current, target):
        raise InvalidTransition(
            f"Work order cannot move from {current} to {target}",
            details={"from": current, "to": target, "allowed": sorted(s.value for s in TRANSITIONS[WOState(current)])},
        )
