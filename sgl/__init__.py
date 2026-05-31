"""SGL — Semantic & Governance Layer (Emergency Bridge MVP).

Reference: docs/AI_Semantic_Interop_Layer_spec_v0.3.md
Public API: run_bridge plus the core models/engines.
"""
from __future__ import annotations

from .adapters.cap import CapParseError, parse_cap
from .approval import build_approval_view, evaluate_approval
from .audit import AuditStore
from .calibration import calibrate_confidence, expected_calibration_error
from .drafter import draft_edxl_rm
from .governance import governance_guard
from .inference import (
    AI_infer_causal_relation,
    AI_infer_resource_types,
    infer_response,
    raw_type_score,
)
from .models import (
    BridgeResult,
    CalibrationSet,
    GeoData,
    GovernanceDecision,
    InferredActions,
    ResourceQuantities,
    SemanticObject,
    Trust,
)
from .normalizer import normalize_cap
from .pipeline import run_bridge
from .quantity import quantity_track, rule_based_quantity
from .sicp import build_sicp

__version__ = "0.3.0"

__all__ = [
    "run_bridge",
    "parse_cap",
    "CapParseError",
    "normalize_cap",
    "infer_response",
    "AI_infer_resource_types",
    "AI_infer_causal_relation",
    "raw_type_score",
    "quantity_track",
    "rule_based_quantity",
    "calibrate_confidence",
    "expected_calibration_error",
    "governance_guard",
    "draft_edxl_rm",
    "build_approval_view",
    "evaluate_approval",
    "build_sicp",
    "AuditStore",
    "BridgeResult",
    "CalibrationSet",
    "GeoData",
    "GovernanceDecision",
    "InferredActions",
    "ResourceQuantities",
    "SemanticObject",
    "Trust",
]
