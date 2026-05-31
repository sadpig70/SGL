"""GovernanceGuard — authority/policy/threshold checks (DESIGN: Governance).

Reference section 8.1 encodes the approval policy table. When confidence=None
(uncalibrated), human approval is forced (section 6). When the source is
unverified, the request is blocked (section 3 Ingest, section 14 forgery/tampering).
"""
from __future__ import annotations

from .models import (
    GovernanceDecision,
    InferredActions,
    SemanticObject,
    Trust,
)

# Section 8.1 default policy per action. (human, authority)
# action -> (human_required, authority_required)
_POLICY = {
    "info_report": (False, False),       # information transform / situation report
    "resource_type_draft": (True, True), # resource request type draft
    "quantity_confirm": (True, True),    # resource request quantity confirmation
    "dispatch": (True, True),            # actual dispatch order (authority required)
    "evac_hospital": (True, True),       # evacuation / hospital assignment
}

# Actions the AI must never execute alone -> always treated as block candidates
_AI_FORBIDDEN_ACTIONS = {"dispatch", "evac_hospital", "quantity_confirm"}


def governance_guard(obj: SemanticObject, inferred: InferredActions,
                     trust: Trust, action: str = "resource_type_draft",
                     authority: str = "emergency_operation_center") -> GovernanceDecision:
    """SemanticObject + inference + confidence -> GovernanceDecision.

    Branch priority:
      1) source unverified/unsigned -> block
      2) AI-forbidden action with unconfirmed quantity -> block (quantity gate)
      3) confidence=None -> force require_human
      4) human/authority requirement per the policy table
    """
    reasons: list[str] = []
    prov = obj.provenance

    # 1) Source verification failed -> block
    if not prov.signature_valid or not prov.source_authority_verified:
        return GovernanceDecision(
            disposition="block",
            reasons=["source_unverified"],
            human_approval_required=True,
            authority_required=True,
            authority=authority,
        )

    human_req, auth_req = _POLICY.get(action, (True, True))

    # 2) Quantity gate — block if an action needs confirmed quantity but it is not
    if action in {"quantity_confirm", "dispatch", "evac_hospital"}:
        if not inferred.quantities.confirmed:
            reasons.append("quantity_not_confirmed")
            return GovernanceDecision(
                disposition="block",
                reasons=reasons,
                human_approval_required=True,
                authority_required=True,
                authority=authority,
            )

    # 3) Uncalibrated confidence -> force human approval (section 6)
    if trust.type_inference_confidence is None:
        reasons.append("uncalibrated_confidence_force_human")
        human_req = True

    # 4) Policy decision
    if auth_req:
        disposition = "require_authority"
        reasons.append(f"policy:{action}:authority")
    elif human_req:
        disposition = "require_human"
        reasons.append(f"policy:{action}:human")
    else:
        disposition = "allow"
        reasons.append(f"policy:{action}:allow")

    return GovernanceDecision(
        disposition=disposition,
        reasons=reasons,
        human_approval_required=human_req,
        authority_required=auth_req,
        authority=authority if auth_req else None,
    )
