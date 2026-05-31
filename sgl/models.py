"""Core data structures — SGL common semantic object and pipeline models.

Reference: docs/AI_Semantic_Interop_Layer_spec_v0.3.md sections 4, 5, 6, 8.
Design principles: always retain the raw source, separate type from quantity,
record uncalibrated confidence as null.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Any, Literal, Optional

# --- Enumerations ------------------------------------------------------------

Severity = Literal["unknown", "minor", "moderate", "severe", "extreme"]
Urgency = Literal["unknown", "past", "future", "expected", "immediate"]
Certainty = Literal["unknown", "unlikely", "possible", "likely", "observed"]

QuantityStatus = Literal["pending_human_input", "rule_estimated", "confirmed"]

# Governance decision — section 8.1 approval policy table
Disposition = Literal["allow", "require_human", "require_authority", "block"]


# --- 1. Semantics normalized from existing standards (NIEM/CAP mapping) ------

@dataclass(frozen=True)
class EventInfo:
    id: str
    type: str                      # NIEM EM event taxonomy reference (e.g. earthquake)
    severity: Severity = "unknown"
    urgency: Urgency = "unknown"
    certainty: Certainty = "unknown"


@dataclass(frozen=True)
class LocationInfo:
    type: str = "point"            # point | polygon
    coordinates: list = field(default_factory=list)
    urban: bool = False            # urban flag (assists relation inference)


@dataclass(frozen=True)
class TimeInfo:
    observed_at: Optional[str] = None
    valid_until: Optional[str] = None


# --- 2. SGL inference (absent from existing standards) ----------------------

@dataclass(frozen=True)
class Relation:
    """Relation inference result — type only (section 5.1). No quantities."""
    kind: str                      # event_to_resource | location_to_jurisdiction | ...
    subject: str
    obj: str


@dataclass(frozen=True)
class ResourceQuantities:
    """Quantity track — no standalone AI estimation (section 5). Rule/human only."""
    status: QuantityStatus = "pending_human_input"
    method: Optional[str] = None
    values: dict = field(default_factory=dict)   # {resource_type: int}

    @property
    def confirmed(self) -> bool:
        return self.status == "confirmed"


@dataclass(frozen=True)
class InferredActions:
    resource_types: list = field(default_factory=list)     # AI inference: "type" only
    relations: list = field(default_factory=list)
    quantities: ResourceQuantities = field(default_factory=ResourceQuantities)


# --- 3. Governance metadata ------------------------------------------------

@dataclass(frozen=True)
class Provenance:
    source_protocol: str
    source_message_id: str
    source_authority_verified: bool = False
    signature_valid: bool = False


@dataclass(frozen=True)
class Trust:
    """Calibrated confidence (section 6). When uncalibrated, confidence=None."""
    type_inference_confidence: Optional[float] = None
    calibration_method: Optional[str] = None
    requires_human_approval: bool = True


@dataclass(frozen=True)
class AuditMeta:
    transformation_id: str
    raw_source_retained: bool = True
    explanation_available: bool = True


@dataclass(frozen=True)
class SemanticObject:
    """Common semantic object (section 4). A view for inference/routing, not the
    authoritative source."""
    event: EventInfo
    location: LocationInfo
    time: TimeInfo
    provenance: Provenance
    trust: Trust = field(default_factory=Trust)
    audit: Optional[AuditMeta] = None
    inferred: InferredActions = field(default_factory=InferredActions)
    raw_source: Any = None         # raw source always retained (section 4.1)

    def with_inferred(self, inferred: InferredActions) -> "SemanticObject":
        return replace(self, inferred=inferred)

    def with_trust(self, trust: Trust) -> "SemanticObject":
        return replace(self, trust=trust)


# --- Pipeline helper models -------------------------------------------------

@dataclass(frozen=True)
class ParsedCap:
    identifier: str
    sender: str
    sent: Optional[str]
    status: str                    # Actual | Exercise | Test ...
    msg_type: str                  # Alert | Update | Cancel
    event: str
    severity: Severity
    urgency: Urgency
    certainty: Certainty
    area_desc: str
    polygon: list
    raw: Any                       # raw source retained


@dataclass(frozen=True)
class CalibrationSet:
    """Calibration training data — history of past human approvals/rejections."""
    scores: list = field(default_factory=list)    # list[float] raw model scores
    labels: list = field(default_factory=list)    # list[int] 1=approval hit, 0=reject

    @property
    def size(self) -> int:
        return len(self.labels)


@dataclass(frozen=True)
class Calibrated:
    value: Optional[float]
    method: Optional[str] = None
    fallback: Optional[str] = None
    ece: Optional[float] = None


@dataclass(frozen=True)
class GeoData:
    """External geo/population data — for deterministic quantity estimation (section 5)."""
    population_density: float       # persons/km^2
    building_collapse_risk: float   # 0..1
    area_km2: float = 1.0


@dataclass(frozen=True)
class GovernanceDecision:
    disposition: Disposition
    reasons: list = field(default_factory=list)
    human_approval_required: bool = True
    authority_required: bool = False
    authority: Optional[str] = None


@dataclass(frozen=True)
class ApprovalView:
    """Friction-by-design approval UI view (section 8)."""
    counter_evidence: list = field(default_factory=list)   # surface counter-evidence on top
    low_confidence_fields: list = field(default_factory=list)  # fields requiring acknowledgement
    quantity_locked: bool = True                            # quantity gate
    abort_one_click: bool = True                            # abort asymmetry
    approve_confirmations: int = 2                          # multiple approval confirmations
    pace_guard_min_seconds: float = 0.0                     # minimum review time


@dataclass(frozen=True)
class ApprovalOutcome:
    approved: bool
    pace_warning: bool = False
    blocked_reason: Optional[str] = None


@dataclass(frozen=True)
class BridgeResult:
    blocked: bool = False
    reason: Optional[str] = None
    semantic_object: Optional[SemanticObject] = None
    inferred: Optional[InferredActions] = None
    trust: Optional[Trust] = None
    decision: Optional[GovernanceDecision] = None
    draft: Optional[dict] = None
    approval_view: Optional[ApprovalView] = None
    sicp: Optional[dict] = None
    audit_chain: list = field(default_factory=list)
    audit_valid: bool = True
