"""TargetDrafter — EDXL-RM draft generation (DESIGN: Drafter.DraftEdxlRm).

Reference sections 11.1, 12. Types are recorded as confirmed, but quantities are
locked (marked unconfirmed) whenever status != confirmed. A simplified dict
representation of an EDXL-RM ResourceMessage.
"""
from __future__ import annotations

from .models import InferredActions, SemanticObject

EDXL_RM_VERSION = "1.0"


def draft_edxl_rm(obj: SemanticObject, inferred: InferredActions) -> dict:
    """SemanticObject + inference -> EDXL-RM RequestResource draft (dict).

    When quantities are unconfirmed, each resource's quantity is None + locked=True.
    """
    q = inferred.quantities
    resources = []
    for rtype in inferred.resource_types:
        if q.confirmed:
            quantity = q.values.get(rtype)
            locked = False
        else:
            quantity = None
            locked = True
        resources.append({
            "resource_type": rtype,
            "quantity": quantity,        # None when unconfirmed
            "quantity_locked": locked,
            "quantity_status": q.status,
        })

    return {
        "edxl_rm_version": EDXL_RM_VERSION,
        "message_type": "RequestResource",
        "is_draft": True,                # draft — pre-approval
        "incident": {
            "id": obj.event.id,
            "event_type": obj.event.type,
            "severity": obj.event.severity,
        },
        "area_polygon": obj.location.coordinates,
        "resources": resources,
        "quantity_status": q.status,
        "provenance": {
            "source_protocol": obj.provenance.source_protocol,
            "source_message_id": obj.provenance.source_message_id,
        },
    }
