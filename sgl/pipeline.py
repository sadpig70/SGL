"""RunBridge — processing-flow orchestration (DESIGN: Pipeline).

Reference section 3 SGL_Flow:
  Ingest -> Normalize -> InferType -> EstimateQuantity -> Calibrate ->
  Govern -> Draft -> Approve(view) -> (Dispatch after approval) -> Audit
"""
from __future__ import annotations

from typing import Any, Optional

from .adapters.cap import CapParseError, parse_cap
from .approval import build_approval_view
from .audit import AuditStore
from .calibration import calibrate_confidence
from .drafter import draft_edxl_rm
from .governance import governance_guard
from .inference import infer_response, raw_type_score
from .models import (
    BridgeResult,
    CalibrationSet,
    GeoData,
    SemanticObject,
    Trust,
)
from .normalizer import normalize_cap
from .quantity import quantity_track
from .sicp import build_sicp


def run_bridge(raw_cap: Any, calib_history: Optional[CalibrationSet] = None,
               external_data: Optional[GeoData] = None,
               human_quantity: Optional[dict] = None,
               action: str = "resource_type_draft",
               transformation_id: str = "sgl-transform-001") -> BridgeResult:
    """CAP -> EDXL-RM type draft + governance, the full flow.

    Invariants:
      - raw source retained (raw_source_retained)
      - if quantity is not confirmed, the draft locks quantities
      - if confidence is None, human approval is forced
      - every step is appended to the audit log, and the hash chain stays intact
    """
    calib_history = calib_history or CalibrationSet()
    audit = AuditStore()

    # 1) Ingest — parse + signature/source verification
    try:
        parsed, prov = parse_cap(raw_cap)
    except CapParseError as exc:
        audit.append("ingest_failed", {"error": str(exc)})
        return BridgeResult(blocked=True, reason=f"cap_parse_error:{exc}",
                            audit_chain=audit.chain, audit_valid=audit.verify())
    audit.append("ingest", {"id": parsed.identifier,
                            "signature_valid": prov.signature_valid,
                            "authority_verified": prov.source_authority_verified})

    # Early block if the source is unverified
    if not prov.signature_valid or not prov.source_authority_verified:
        audit.append("blocked", {"reason": "unverified_source"})
        return BridgeResult(blocked=True, reason="unverified_source",
                            audit_chain=audit.chain, audit_valid=audit.verify())

    # 2) Normalize — common semantic object
    obj: SemanticObject = normalize_cap(parsed, prov, transformation_id)
    audit.append("normalize", {"event_id": obj.event.id, "type": obj.event.type,
                               "raw_retained": obj.audit.raw_source_retained})

    # 3) InferType — type inference (AI), quantity stays pending
    inferred = infer_response(obj)
    audit.append("infer_type", {"resource_types": inferred.resource_types,
                                "relations": [r.kind for r in inferred.relations]})

    # 4) EstimateQuantity — rule/human only (no standalone AI)
    quantities = quantity_track(obj, inferred.resource_types,
                                external_data, human_quantity)
    inferred = type(inferred)(resource_types=inferred.resource_types,
                              relations=inferred.relations,
                              quantities=quantities)
    obj = obj.with_inferred(inferred)
    audit.append("estimate_quantity", {"status": quantities.status,
                                       "method": quantities.method})

    # 5) Calibrate — confidence calibration (None when uncalibrated)
    raw_score = raw_type_score(obj, inferred.resource_types)
    calibrated = calibrate_confidence(raw_score, calib_history)
    trust = Trust(
        type_inference_confidence=calibrated.value,
        calibration_method=calibrated.method,
        requires_human_approval=(calibrated.value is None),
    )
    obj = obj.with_trust(trust)
    audit.append("calibrate", {"raw_score": round(raw_score, 4),
                               "calibrated": calibrated.value,
                               "ece": calibrated.ece,
                               "fallback": calibrated.fallback})

    # 6) Govern — authority/policy/threshold
    decision = governance_guard(obj, inferred, trust, action=action)
    audit.append("govern", {"disposition": decision.disposition,
                            "reasons": decision.reasons})

    # 7) Draft — EDXL-RM draft (quantity locked)
    draft = draft_edxl_rm(obj, inferred)
    audit.append("draft", {"resources": len(draft["resources"]),
                           "quantity_status": draft["quantity_status"]})

    # 8) Approve — friction-by-design approval view
    view = build_approval_view(obj, inferred, trust, decision)
    audit.append("approval_view", {"counter_evidence": len(view.counter_evidence),
                                   "quantity_locked": view.quantity_locked,
                                   "confirmations": view.approve_confirmations})

    # SICP block (A2A payload)
    sicp = build_sicp(obj, inferred, trust, decision)
    audit.append("sicp", {"version": sicp["sicp_version"],
                          "disposition": sicp["governance"]["disposition"]})

    return BridgeResult(
        blocked=(decision.disposition == "block"),
        reason=None if decision.disposition != "block" else ";".join(decision.reasons),
        semantic_object=obj,
        inferred=inferred,
        trust=trust,
        decision=decision,
        draft=draft,
        approval_view=view,
        sicp=sicp,
        audit_chain=audit.chain,
        audit_valid=audit.verify(),
    )
