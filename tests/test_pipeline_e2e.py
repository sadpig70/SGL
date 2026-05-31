"""TestPipelineE2E — CAP->EDXL-RM full flow + section 13 evaluation metrics.

DESIGN: Tests.TestPipelineE2E.
"""
from sgl.models import GeoData
from sgl.pipeline import run_bridge
from tests.fixtures import (
    miscalibrated_history,
    valid_cap,
    valid_cap_xml,
    well_calibrated_history,
)


def test_e2e_happy_path_dict():
    result = run_bridge(valid_cap(), calib_history=well_calibrated_history())
    assert result.blocked is False
    assert result.semantic_object.event.type == "earthquake"
    assert "search_and_rescue_team" in result.inferred.resource_types
    assert result.draft["message_type"] == "RequestResource"
    assert result.draft["is_draft"] is True
    assert result.audit_valid is True
    assert result.trust.type_inference_confidence is not None


def test_e2e_xml_input():
    result = run_bridge(valid_cap_xml(), calib_history=well_calibrated_history())
    assert result.semantic_object.event.type == "flood"
    assert result.audit_valid is True


def test_e2e_unverified_source_blocked():
    result = run_bridge(valid_cap(sender="spam@evil.com"))
    assert result.blocked is True
    assert result.reason == "unverified_source"
    assert result.audit_valid is True


def test_e2e_parse_error_blocked():
    bad = valid_cap()
    del bad["msgType"]
    result = run_bridge(bad)
    assert result.blocked is True
    assert "cap_parse_error" in result.reason


# --- section 13 evaluation metrics -----------------------------------------

def test_metric_quantity_locked_without_data():
    """Without quantity data, all draft quantities are locked/None."""
    result = run_bridge(valid_cap(), calib_history=well_calibrated_history())
    assert result.draft["quantity_status"] == "pending_human_input"
    for r in result.draft["resources"]:
        assert r["quantity"] is None
        assert r["quantity_locked"] is True


def test_metric_quantity_rule_estimated_with_geo():
    """With external data, quantities are rule-estimated — no AI involvement."""
    geo = GeoData(population_density=20_000, building_collapse_risk=0.5, area_km2=2.0)
    result = run_bridge(valid_cap(), calib_history=well_calibrated_history(),
                        external_data=geo)
    assert result.inferred.quantities.status == "rule_estimated"
    assert result.inferred.quantities.method == "per_capita_template_v1"
    assert all(v >= 1 for v in result.inferred.quantities.values.values())


def test_metric_human_confirmed_quantity():
    result = run_bridge(valid_cap(), calib_history=well_calibrated_history(),
                        human_quantity={"ambulance": 12})
    assert result.inferred.quantities.status == "confirmed"
    assert result.inferred.quantities.values["ambulance"] == 12


def test_metric_uncalibrated_forces_human():
    """ECE below threshold -> confidence None + human approval forced."""
    result = run_bridge(valid_cap(), calib_history=miscalibrated_history())
    assert result.trust.type_inference_confidence is None
    assert result.trust.requires_human_approval is True


def test_metric_raw_traceability_100pct():
    result = run_bridge(valid_cap(), calib_history=well_calibrated_history())
    assert result.semantic_object.audit.raw_source_retained is True
    assert result.semantic_object.raw_source is not None


def test_metric_audit_log_complete():
    """Every core step is recorded in the audit log."""
    result = run_bridge(valid_cap(), calib_history=well_calibrated_history())
    steps = {r["step"] for r in result.audit_chain}
    for expected in ("ingest", "normalize", "infer_type", "estimate_quantity",
                     "calibrate", "govern", "draft", "approval_view", "sicp"):
        assert expected in steps


def test_metric_type_inference_adequacy():
    """Resource type inference adequacy >= 90% — sample of known event types."""
    cases = {
        "earthquake": "search_and_rescue_team",
        "flood": "rescue_boat",
        "fire": "fire_engine",
        "building_collapse": "rescue_robot",
        "wildfire": "fire_engine",
        "tsunami": "evacuation_bus",
        "hazmat": "hazmat_team",
    }
    hits = 0
    for event, expected in cases.items():
        result = run_bridge(valid_cap(event=event, severity="Severe"),
                            calib_history=well_calibrated_history())
        if expected in result.inferred.resource_types:
            hits += 1
    assert hits / len(cases) >= 0.90


def test_metric_sicp_block_carries_governance():
    result = run_bridge(valid_cap(), calib_history=well_calibrated_history())
    assert result.sicp["carrier"] == "A2A"
    assert result.sicp["sicp_version"] == "0.3"
    assert result.sicp["governance"]["disposition"] in (
        "require_authority", "require_human", "allow")
    assert result.sicp["fallback"]["raw_message_available"] is True
