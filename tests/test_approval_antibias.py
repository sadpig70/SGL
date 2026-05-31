"""TestApprovalAntiBias — quantity gate/low-confidence lock/pace guard
(DESIGN: Tests.TestApprovalAntiBias).

Reference section 8 intentional friction.
"""
from sgl.approval import build_approval_view, evaluate_approval
from sgl.adapters.cap import parse_cap
from sgl.governance import governance_guard
from sgl.inference import infer_response
from sgl.models import GovernanceDecision, InferredActions, ResourceQuantities, Trust
from sgl.normalizer import normalize_cap
from tests.fixtures import valid_cap


def _setup(action="resource_type_draft", conf=0.9, confirmed_qty=False):
    parsed, prov = parse_cap(valid_cap())
    obj = normalize_cap(parsed, prov)
    inferred = infer_response(obj)
    if confirmed_qty:
        inferred = InferredActions(
            resource_types=inferred.resource_types,
            relations=inferred.relations,
            quantities=ResourceQuantities(status="confirmed", method="human_input",
                                          values={t: 2 for t in inferred.resource_types}),
        )
    trust = Trust(type_inference_confidence=conf,
                  requires_human_approval=(conf is None))
    decision = governance_guard(obj, inferred, trust, action=action)
    view = build_approval_view(obj, inferred, trust, decision)
    return obj, inferred, trust, decision, view


def test_quantity_locked_when_pending():
    _, _, _, _, view = _setup()
    assert view.quantity_locked is True


def test_low_confidence_surfaced_as_counter_evidence():
    _, _, _, _, view = _setup(conf=0.5)
    assert "type_inference_confidence" in view.low_confidence_fields
    assert any("low type confidence" in c for c in view.counter_evidence)


def test_uncalibrated_confidence_surfaced():
    _, _, _, _, view = _setup(conf=None)
    assert any("UNCALIBRATED" in c for c in view.counter_evidence)
    assert "type_inference_confidence" in view.low_confidence_fields


def test_abort_is_one_click():
    _, _, _, decision, view = _setup()
    outcome = evaluate_approval(view, decision, operator_approved=False)
    assert outcome.approved is False
    assert outcome.blocked_reason is None     # abort with no friction


def test_approval_requires_multiple_confirmations():
    _, _, _, decision, view = _setup(confirmed_qty=True)
    # only one confirmation -> rejected
    outcome = evaluate_approval(view, decision, operator_approved=True,
                               confirmations_given=1, review_seconds=999,
                               low_conf_acknowledged=set(view.low_confidence_fields))
    assert outcome.approved is False
    assert outcome.blocked_reason == "insufficient_confirmations"


def test_pace_guard_warns_on_fast_approval():
    _, _, _, decision, view = _setup(confirmed_qty=True)
    outcome = evaluate_approval(view, decision, operator_approved=True,
                               confirmations_given=view.approve_confirmations,
                               review_seconds=0.0,
                               low_conf_acknowledged=set(view.low_confidence_fields))
    assert outcome.approved is False
    assert outcome.pace_warning is True


def test_low_confidence_must_be_acknowledged():
    _, _, _, decision, view = _setup(conf=0.5, confirmed_qty=True)
    outcome = evaluate_approval(view, decision, operator_approved=True,
                               confirmations_given=view.approve_confirmations,
                               review_seconds=999,
                               low_conf_acknowledged=set())   # not acknowledged
    assert outcome.approved is False
    assert "low_confidence_unacknowledged" in (outcome.blocked_reason or "")


def test_full_friction_approval_succeeds():
    _, _, _, decision, view = _setup(confirmed_qty=True)
    outcome = evaluate_approval(view, decision, operator_approved=True,
                               confirmations_given=view.approve_confirmations,
                               review_seconds=view.pace_guard_min_seconds + 1,
                               low_conf_acknowledged=set(view.low_confidence_fields))
    assert outcome.approved is True


def test_governance_block_prevents_approval():
    decision = GovernanceDecision(disposition="block", reasons=["source_unverified"])
    _, _, _, _, view = _setup()
    outcome = evaluate_approval(view, decision, operator_approved=True,
                               confirmations_given=99, review_seconds=999,
                               low_conf_acknowledged=set(view.low_confidence_fields))
    assert outcome.approved is False
    assert outcome.blocked_reason == "governance_block"
