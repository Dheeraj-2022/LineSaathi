"""Role-based access control. The single source of truth for what each role may do."""
from __future__ import annotations

from enum import Enum


class Role(str, Enum):
    TECHNICIAN = "technician"
    SUPERVISOR = "supervisor"
    MAINTENANCE_HEAD = "maintenance_head"
    PLANT_ADMIN = "plant_admin"


ROLE_LABELS = {
    Role.TECHNICIAN: "Technician",
    Role.SUPERVISOR: "Supervisor",
    Role.MAINTENANCE_HEAD: "Maintenance Head",
    Role.PLANT_ADMIN: "Plant Administrator",
}

# Default spending limits (INR). Organisations override these in settings.role_limits,
# and individual users may carry their own approval_limit.
DEFAULT_ROLE_LIMITS = {
    Role.TECHNICIAN.value: 0,
    Role.SUPERVISOR.value: 10_000,
    Role.MAINTENANCE_HEAD.value: 1_00_000,
    Role.PLANT_ADMIN.value: 5_00_000,
}

# Escalation order used when routing approvals.
APPROVAL_CHAIN = [Role.SUPERVISOR.value, Role.MAINTENANCE_HEAD.value, Role.PLANT_ADMIN.value]

ALL_ROLES = frozenset(Role)

P = {
    # Every role may report a breakdown by voice. The voice agent opens and works the work order,
    # so voice users also hold workorder.create/execute; spending still follows each user's approval
    # limit and nobody can approve their own request.
    "voice.use": ALL_ROLES,
    "workorder.create": ALL_ROLES,
    "workorder.execute": ALL_ROLES,
    "workorder.read": {Role.TECHNICIAN, Role.SUPERVISOR, Role.MAINTENANCE_HEAD, Role.PLANT_ADMIN},
    "workorder.read_all": {Role.MAINTENANCE_HEAD, Role.PLANT_ADMIN},
    "workorder.cancel": {Role.SUPERVISOR, Role.MAINTENANCE_HEAD},
    "approval.read": {Role.SUPERVISOR, Role.MAINTENANCE_HEAD, Role.PLANT_ADMIN},
    "approval.decide": {Role.SUPERVISOR, Role.MAINTENANCE_HEAD, Role.PLANT_ADMIN},
    "inventory.read": {Role.TECHNICIAN, Role.SUPERVISOR, Role.MAINTENANCE_HEAD, Role.PLANT_ADMIN},
    "inventory.flag": {Role.TECHNICIAN, Role.SUPERVISOR, Role.MAINTENANCE_HEAD},
    "inventory.manage": {Role.SUPERVISOR, Role.MAINTENANCE_HEAD, Role.PLANT_ADMIN},
    "purchase.read": {Role.TECHNICIAN, Role.SUPERVISOR, Role.MAINTENANCE_HEAD, Role.PLANT_ADMIN},
    "purchase.manage": {Role.SUPERVISOR, Role.MAINTENANCE_HEAD, Role.PLANT_ADMIN},
    "analytics.read": {Role.SUPERVISOR, Role.MAINTENANCE_HEAD, Role.PLANT_ADMIN},
    "audit.read": {Role.SUPERVISOR, Role.MAINTENANCE_HEAD, Role.PLANT_ADMIN},
    "handover.read": {Role.TECHNICIAN, Role.SUPERVISOR, Role.MAINTENANCE_HEAD, Role.PLANT_ADMIN},
    "handover.generate": {Role.TECHNICIAN, Role.SUPERVISOR, Role.MAINTENANCE_HEAD},
    "asset.read": {Role.TECHNICIAN, Role.SUPERVISOR, Role.MAINTENANCE_HEAD, Role.PLANT_ADMIN},
    "admin.manage": {Role.PLANT_ADMIN},
}


def has_permission(role: str, permission: str) -> bool:
    allowed = P.get(permission)
    if allowed is None:
        raise KeyError(f"Unknown permission {permission}")
    try:
        return Role(role) in allowed
    except ValueError:
        return False


def permissions_for(role: str) -> list[str]:
    return sorted(p for p in P if has_permission(role, p))
