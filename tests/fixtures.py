"""Shared test fixtures/helpers."""
from __future__ import annotations

from sgl.models import CalibrationSet


def valid_cap(event="earthquake", severity="Extreme", urgency="Immediate",
              certainty="Observed", sender="alert@kma.go.kr",
              identifier="cap-001", signature_valid=True,
              area_desc="Seoul City",
              polygon="37.0,127.0 37.001,127.0 37.001,127.001 37.0,127.0") -> dict:
    cap = {
        "identifier": identifier,
        "sender": sender,
        "sent": "2026-05-31T10:15:00+09:00",
        "status": "Actual",
        "msgType": "Alert",
        "info": {
            "event": event,
            "severity": severity,
            "urgency": urgency,
            "certainty": certainty,
            "area": {"areaDesc": area_desc, "polygon": polygon},
        },
    }
    if signature_valid is not None:
        cap["signature_valid"] = signature_valid
    return cap


def valid_cap_xml() -> str:
    return (
        '<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2">'
        '<identifier>cap-xml-001</identifier>'
        '<sender>alert@safekorea.go.kr</sender>'
        '<sent>2026-05-31T10:15:00+09:00</sent>'
        '<status>Actual</status>'
        '<msgType>Alert</msgType>'
        '<info>'
        '<event>flood</event>'
        '<severity>Severe</severity>'
        '<urgency>Immediate</urgency>'
        '<certainty>Likely</certainty>'
        '<area>'
        '<areaDesc>Riverside City</areaDesc>'
        '<polygon>37.0,127.0 37.1,127.0 37.1,127.1 37.0,127.0</polygon>'
        '</area>'
        '</info>'
        '<Signature xmlns="http://www.w3.org/2000/09/xmldsig#">'
        '<SignatureValue>demo</SignatureValue>'
        '</Signature>'
        '</alert>'
    )


def well_calibrated_history() -> CalibrationSet:
    """A well-calibrated history with ECE~0 (10 bins x 20 samples)."""
    scores, labels = [], []
    for b in range(10):
        center = (b + 0.5) / 10.0
        ones = round(center * 20)
        for i in range(20):
            scores.append(center)
            labels.append(1 if i < ones else 0)
    return CalibrationSet(scores=scores, labels=labels)


def miscalibrated_history() -> CalibrationSet:
    """A history with large ECE — high-confidence scores but zero actual hits."""
    scores = [0.9] * 50
    labels = [0] * 50
    return CalibrationSet(scores=scores, labels=labels)


def tiny_history() -> CalibrationSet:
    """A history with insufficient samples."""
    return CalibrationSet(scores=[0.9, 0.8, 0.7], labels=[1, 1, 0])
