"""ApprovalUI — automation-bias-resistant approval (DESIGN: Approval).

Reference section 8: intentional friction. Surface counter-evidence on top, force
acknowledgement of low-confidence fields, quantity gate, pace guard, and abort
asymmetry.
"""
from __future__ import annotations

from typing import Optional

from .models import (
    ApprovalOutcome,
    ApprovalView,
    GovernanceDecision,
    InferredActions,
    SemanticObject,
    Trust,
)

LOW_CONFIDENCE_THRESHOLD = 0.75
# Minimum review time per unit of object complexity (seconds) — pace guard
SECONDS_PER_COMPLEXITY = 1.5


def _complexity(obj: SemanticObject, inferred: InferredActions) -> int:
    """Review complexity = resource types + relations + (weight if quantity unconfirmed)."""
    score = len(inferred.resource_types) + len(inferred.relations)
    if not inferred.quantities.confirmed:
        score += 1
    return max(1, score)


def build_approval_view(obj: SemanticObject, inferred: InferredActions,
                        trust: Trust, decision: GovernanceDecision) -> ApprovalView:
    """Build the approval UI view — the AI surfaces its own counter-evidence (section 8)."""
    counter: list[str] = []
    low_conf: list[str] = []

    # Surface counter-evidence
    if trust.type_inference_confidence is None:
        counter.append("type_inference_confidence is UNCALIBRATED (null) — verify manually")
        low_conf.append("type_inference_confidence")
    elif trust.type_inference_confidence < LOW_CONFIDENCE_THRESHOLD:
        counter.append(
            f"low type confidence {trust.type_inference_confidence} < {LOW_CONFIDENCE_THRESHOLD}")
        low_conf.append("type_inference_confidence")

    if obj.event.certainty in ("possible", "unlikely", "unknown"):
        counter.append(f"event certainty is '{obj.event.certainty}' — not observed")

    if not inferred.quantities.confirmed:
        counter.append("resource quantities NOT confirmed — dispatch locked")

    if "source_unverified" in decision.reasons:
        counter.append("SOURCE UNVERIFIED — message authenticity not established")

    complexity = _complexity(obj, inferred)
    pace_min = round(complexity * SECONDS_PER_COMPLEXITY, 2)

    # Number of approval confirmations: stronger friction when authority is required
    confirmations = 3 if decision.authority_required else 2

    return ApprovalView(
        counter_evidence=counter,
        low_confidence_fields=low_conf,
        quantity_locked=not inferred.quantities.confirmed,   # quantity gate
        abort_one_click=True,                                 # abort asymmetry
        approve_confirmations=confirmations,
        pace_guard_min_seconds=pace_min,
    )


def evaluate_approval(view: ApprovalView, decision: GovernanceDecision,
                      *, operator_approved: bool,
                      confirmations_given: int = 0,
                      review_seconds: float = 0.0,
                      low_conf_acknowledged: Optional[set] = None) -> ApprovalOutcome:
    """Evaluate an approval attempt — enforce the friction rules.

    For approval to succeed:
      - the decision must not be a block
      - the number of confirmations must be met
      - every low-confidence field must be individually acknowledged
      - pace guard: if review time is below the minimum, warn (downgrade approved to False)
    Abort (operator_approved=False) always succeeds in one click.
    """
    low_conf_acknowledged = low_conf_acknowledged or set()

    # Abort is always easy (safe-direction asymmetry)
    if not operator_approved:
        return ApprovalOutcome(approved=False, pace_warning=False,
                               blocked_reason=None)

    # If governance blocked, approval is not possible
    if decision.disposition == "block":
        return ApprovalOutcome(approved=False, blocked_reason="governance_block")

    # Quantity gate — cannot grant dispatch-class approval while locked
    if view.quantity_locked and decision.disposition == "require_authority" \
            and "quantity_not_confirmed" in decision.reasons:
        return ApprovalOutcome(approved=False, blocked_reason="quantity_gate")

    # Force acknowledgement of low-confidence fields
    missing_ack = [f for f in view.low_confidence_fields if f not in low_conf_acknowledged]
    if missing_ack:
        return ApprovalOutcome(approved=False,
                               blocked_reason=f"low_confidence_unacknowledged:{missing_ack}")

    # Confirmations met
    if confirmations_given < view.approve_confirmations:
        return ApprovalOutcome(approved=False, blocked_reason="insufficient_confirmations")

    # Pace guard — warn on abnormally fast approval
    if review_seconds < view.pace_guard_min_seconds:
        return ApprovalOutcome(approved=False, pace_warning=True,
                               blocked_reason="pace_too_fast")

    return ApprovalOutcome(approved=True)
