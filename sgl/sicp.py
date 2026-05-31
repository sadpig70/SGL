"""SICP — A2A payload semantic/governance protocol builder (DESIGN: Sicp).

Reference section 7: SICP is not a new transport protocol but a semantic/governance
block carried inside an A2A message.payload. Transport is delegated to A2A
(carrier='A2A').
"""
from __future__ import annotations

from .models import (
    GovernanceDecision,
    InferredActions,
    SemanticObject,
    Trust,
)

SICP_VERSION = "0.3"


def build_sicp(obj: SemanticObject, inferred: InferredActions,
               trust: Trust, decision: GovernanceDecision) -> dict:
    """Build the SICP 0.3 block carried inside an A2A message.payload."""
    mapping = [{
        "rule": (f"{obj.event.type} + {obj.event.severity} -> "
                 f"{inferred.resource_types} (types only)"),
        "confidence": trust.type_inference_confidence,   # calibrated value or None
        "quantity_status": inferred.quantities.status,
    }]

    return {
        "sicp_version": SICP_VERSION,
        "carrier": "A2A",                       # transport delegated
        "intent": {
            "type": "protocol_bridge",
            "source": "public_disaster_alert",
            "target": "emergency_resource_request",
            "objective": "draft_rescue_resource_request",
        },
        "semantic_object_ref": obj.event.id,
        "mapping": mapping,
        "governance": {
            "source_verified": (obj.provenance.signature_valid
                                and obj.provenance.source_authority_verified),
            "human_approval_required": decision.human_approval_required,
            "authority_required": decision.authority_required,
            "authority": decision.authority,
            "disposition": decision.disposition,
        },
        "audit": {
            "transformation_id": obj.audit.transformation_id if obj.audit else None,
            "raw_source_retained": obj.audit.raw_source_retained if obj.audit else False,
            "explanation_required": True,
        },
        "fallback": {
            "mode": "human_operator_review",
            "raw_message_available": True,
        },
    }
