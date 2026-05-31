"""TestGovernance — section 8.1 policy table branching (DESIGN: Tests.TestGovernance)."""
from sgl.adapters.cap import parse_cap
from sgl.governance import governance_guard
from sgl.inference import infer_response
from sgl.models import InferredActions, ResourceQuantities, Trust
from sgl.normalizer import normalize_cap
from tests.fixtures import valid_cap


def _obj(**kw):
    parsed, prov = parse_cap(valid_cap(**kw))
    return normalize_cap(parsed, prov)


def _calibrated_trust(value=0.9):
    return Trust(type_inference_confidence=value, calibration_method="isotonic-v1",
                 requires_human_approval=False)


def test_unverified_source_blocks():
    obj = _obj(sender="spam@evil.com")
    inferred = infer_response(obj)
    decision = governance_guard(obj, inferred, _calibrated_trust())
    assert decision.disposition == "block"
    assert "source_unverified" in decision.reasons


def test_type_draft_requires_authority():
    obj = _obj()
    inferred = infer_response(obj)
    decision = governance_guard(obj, inferred, _calibrated_trust(),
                                action="resource_type_draft")
    assert decision.disposition == "require_authority"
    assert decision.authority_required is True


def test_uncalibrated_confidence_forces_human():
    obj = _obj()
    inferred = infer_response(obj)
    trust = Trust(type_inference_confidence=None, requires_human_approval=True)
    decision = governance_guard(obj, inferred, trust, action="resource_type_draft")
    assert decision.human_approval_required is True
    assert "uncalibrated_confidence_force_human" in decision.reasons


def test_dispatch_blocked_when_quantity_not_confirmed():
    obj = _obj()
    inferred = infer_response(obj)   # quantities pending
    decision = governance_guard(obj, inferred, _calibrated_trust(), action="dispatch")
    assert decision.disposition == "block"
    assert "quantity_not_confirmed" in decision.reasons


def test_info_report_allowed():
    obj = _obj()
    inferred = infer_response(obj)
    decision = governance_guard(obj, inferred, _calibrated_trust(), action="info_report")
    assert decision.disposition == "allow"


def test_dispatch_with_confirmed_quantity_requires_authority():
    obj = _obj()
    base = infer_response(obj)
    confirmed = InferredActions(
        resource_types=base.resource_types,
        relations=base.relations,
        quantities=ResourceQuantities(status="confirmed", method="human_input",
                                      values={"ambulance": 5}),
    )
    decision = governance_guard(obj, confirmed, _calibrated_trust(), action="dispatch")
    assert decision.disposition == "require_authority"
    assert decision.authority_required is True
