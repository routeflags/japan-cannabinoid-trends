"""Semantic / state-transition guard rules for the task-management index.

Cerberus (`validation.schemas.task_management`) owns *structure* only.  This
module owns the workflow meanings from the plan: terminal states, required
condition-set gates (all refs pass/waived, never "one pass"), waiver
completeness, claim expiry and operation-owned transitions.

These helpers are pure functions over plain dict rows so they can be tested
without a database and reused by facade and audit alike.
"""

from __future__ import annotations

from dataclasses import dataclass

from validation.schemas.task_management import (
    REQUIRED_REF_KINDS,
    TERMINAL_TASK_STATUSES,
)

TERMINAL_STATUSES = tuple(TERMINAL_TASK_STATUSES)

#: Transitions that require arguments/records owned by a dedicated facade
#: operation and therefore cannot be reached through generic ``update_status``.
#: The plan's test perspective explicitly requires direct
#: ``shipping_ready -> shipped`` to be rejected.
OPERATION_OWNED_TARGETS = frozenset(
    {"shipped", "deliverable_ready", "closed"}
)

GATE_KINDS = {
    "accepted": ("acceptance",),
    "shipping": ("acceptance", "storage"),
    "validated": ("validation", "storage"),
    "deliverable": ("validation", "storage"),
}


@dataclass(frozen=True)
class GateResult:
    """Outcome of checking one Required Condition Set gate."""

    satisfied: bool
    kinds: tuple[str, ...]
    missing_kinds: tuple[str, ...]
    unsatisfied_refs: tuple[dict, ...]

    def safe_summary(self) -> str:
        parts = []
        if self.missing_kinds:
            parts.append(
                "missing required kinds: " + ", ".join(self.missing_kinds)
            )
        if self.unsatisfied_refs:
            parts.append(
                f"{len(self.unsatisfied_refs)} required ref(s) not pass/waived"
            )
        return "; ".join(parts) or "satisfied"


def is_terminal(status: str) -> bool:
    return status in TERMINAL_STATUSES


def waiver_is_complete(row: dict) -> bool:
    """``waived`` counts as pass only with owner, reason ref and timestamp."""

    return bool(
        row.get("status") == "waived"
        and str(row.get("waived_by") or "").strip()
        and str(row.get("waiver_reason_ref") or "").strip()
        and str(row.get("waived_at") or "").strip()
    )


def required_ref_passes(row: dict) -> bool:
    if row.get("status") == "pass":
        return True
    return waiver_is_complete(row)


def evaluate_gate(rows: list[dict], kinds: tuple[str, ...]) -> GateResult:
    """Evaluate a gate over *every* required ref of the requested kinds.

    A gate is satisfied only when each requested kind has at least one
    required ref and every ref is ``pass`` or a complete owner ``waived``.
    ``unknown`` / ``missing`` / ``partial`` / ``failed`` / ``pending`` and
    ``collection_failed`` / ``observed_zero`` are not pass.  "One pass" is
    never enough.
    """

    normalized = tuple(kinds)
    missing_kinds: list[str] = []
    unsatisfied: list[dict] = []
    for kind in normalized:
        kind_rows = [row for row in rows if row.get("kind") == kind]
        if not kind_rows:
            missing_kinds.append(kind)
        for row in kind_rows:
            if not required_ref_passes(row):
                unsatisfied.append(row)
    satisfied = not missing_kinds and not unsatisfied
    return GateResult(
        satisfied=satisfied,
        kinds=normalized,
        missing_kinds=tuple(missing_kinds),
        unsatisfied_refs=tuple(unsatisfied),
    )


def valid_required_kind(kind: str) -> bool:
    return kind in REQUIRED_REF_KINDS


def claim_is_active(claim: dict, now: str) -> bool:
    """An active claim is unreleased and not expired (timestamps are ISO Z)."""

    return claim.get("released_at") is None and str(claim.get("expires_at")) > now


def transition_owned_by_operation(to_status: str) -> bool:
    return to_status in OPERATION_OWNED_TARGETS
