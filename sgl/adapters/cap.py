"""CapParser — CAP message parsing + signature/source verification
(DESIGN: Adapters.CapParser).

Reference: section 3 Ingest, section 13 (forged/ambiguous block >=95%,
parse success rate >=99%). Accepts a CAP dict or a CAP 1.2 XML string.
Uses only the standard-library xml.etree, no external dependencies.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import Any, Optional

from ..models import ParsedCap, Provenance

CAP_NS = "urn:oasis:names:tc:emergency:cap:1.2"

# Trusted sender authority whitelist (MVP — production would use PKI/signature checks)
TRUSTED_AUTHORITIES = {
    "kma.go.kr",            # Korea Meteorological Administration
    "safekorea.go.kr",      # Ministry of the Interior and Safety
    "emergency-ops.gov",    # Emergency Operations Center (test)
}

_SEVERITY = {"Extreme", "Severe", "Moderate", "Minor", "Unknown"}
_URGENCY = {"Immediate", "Expected", "Future", "Past", "Unknown"}
_CERTAINTY = {"Observed", "Likely", "Possible", "Unlikely", "Unknown"}

REQUIRED_FIELDS = ("identifier", "sender", "status", "msgType", "info")


class CapParseError(ValueError):
    """Missing required field or format error."""


def _norm(value: str, allowed: set, fallback: str) -> str:
    return value.lower() if value in allowed else fallback


def _parse_polygon(raw: str) -> list:
    """CAP polygon string 'lat,lon lat,lon ...' -> [[lat,lon],...]."""
    if not raw:
        return []
    pts = []
    for token in raw.replace(",", " ").split():
        pts.append(float(token))
    return [[pts[i], pts[i + 1]] for i in range(0, len(pts) - 1, 2)]


def _from_xml(xml_str: str) -> dict:
    """CAP 1.2 XML -> dict (handles both namespaced and bare tags)."""
    try:
        root = ET.fromstring(xml_str)
    except ET.ParseError as exc:
        raise CapParseError(f"malformed xml: {exc}") from exc

    def find(parent, tag):
        el = parent.find(f"{{{CAP_NS}}}{tag}")
        if el is None:
            el = parent.find(tag)  # when no namespace is present
        return el

    def text(parent, tag, default=""):
        el = find(parent, tag)
        return el.text.strip() if el is not None and el.text else default

    info = find(root, "info")
    area = find(info, "area") if info is not None else None
    # Detect XML-DSig enveloped signature (MVP: presence only — production verifies crypto)
    sig_el = root.find("{http://www.w3.org/2000/09/xmldsig#}Signature")
    if sig_el is None:
        sig_el = find(root, "Signature")
    return {
        "identifier": text(root, "identifier"),
        "sender": text(root, "sender"),
        "sent": text(root, "sent") or None,
        "status": text(root, "status"),
        "msgType": text(root, "msgType"),
        "signature": True if sig_el is not None else None,
        "info": {
            "event": text(info, "event") if info is not None else "",
            "severity": text(info, "severity") if info is not None else "",
            "urgency": text(info, "urgency") if info is not None else "",
            "certainty": text(info, "certainty") if info is not None else "",
            "area": {
                "areaDesc": text(area, "areaDesc") if area is not None else "",
                "polygon": text(area, "polygon") if area is not None else "",
            },
        } if info is not None else None,
    }


def _verify_provenance(sender: str, signature: Any, declared_valid: Optional[bool]) -> tuple:
    """Verify source authority + signature.

    MVP rule: if the sender domain is in the whitelist, authority is verified.
    If a signature is explicitly provided, follow declared_valid; otherwise False.
    """
    domain = sender.split("@")[-1].strip().lower() if sender else ""
    authority_verified = any(domain == a or domain.endswith("." + a)
                             for a in TRUSTED_AUTHORITIES)
    if declared_valid is not None:
        signature_valid = bool(declared_valid)
    else:
        # If a signature object is present, treat it as valid (demo); otherwise unsigned
        signature_valid = signature is not None
    return authority_verified, signature_valid


def parse_cap(raw_cap: Any) -> tuple:
    """CAP(dict|xml) -> (ParsedCap, Provenance).

    Raises CapParseError on missing required fields / format errors. The raw
    source is retained in ParsedCap.raw.
    """
    if isinstance(raw_cap, str):
        data = _from_xml(raw_cap)
    elif isinstance(raw_cap, dict):
        data = raw_cap
    else:
        raise CapParseError("unsupported cap input type")

    # Required-field validation (forged/ambiguous block)
    missing = [f for f in REQUIRED_FIELDS if not data.get(f)]
    if missing:
        raise CapParseError(f"missing required fields: {missing}")

    info = data["info"]
    if not isinstance(info, dict) or not info.get("event"):
        raise CapParseError("missing info.event")

    area = info.get("area") or {}
    parsed = ParsedCap(
        identifier=data["identifier"],
        sender=data["sender"],
        sent=data.get("sent"),
        status=data["status"],
        msg_type=data["msgType"],
        event=info["event"],
        severity=_norm(info.get("severity", ""), _SEVERITY, "unknown"),
        urgency=_norm(info.get("urgency", ""), _URGENCY, "unknown"),
        certainty=_norm(info.get("certainty", ""), _CERTAINTY, "unknown"),
        area_desc=area.get("areaDesc", ""),
        polygon=_parse_polygon(area.get("polygon", "")),
        raw=raw_cap,
    )

    authority_verified, signature_valid = _verify_provenance(
        parsed.sender, data.get("signature"), data.get("signature_valid"))
    prov = Provenance(
        source_protocol="CAP",
        source_message_id=parsed.identifier,
        source_authority_verified=authority_verified,
        signature_valid=signature_valid,
    )
    return parsed, prov
