"""AISIL Normalizer — ParsedCap -> SemanticObject (DESIGN: Normalizer.NormalizeCap).

Reference: section 4 common semantic object. Maps CAP severity/urgency/certainty
directly and retains the raw source (section 4.1). Inference (inferred) is still empty.
"""
from __future__ import annotations

from .models import (
    AuditMeta,
    EventInfo,
    LocationInfo,
    ParsedCap,
    Provenance,
    SemanticObject,
    TimeInfo,
)

# Urban-detection keywords (assists relation inference — area_desc heuristic)
_URBAN_HINTS = ("city", "downtown", "urban", "metro", "district")


def _is_urban(area_desc: str) -> bool:
    low = area_desc.lower()
    return any(h in low for h in _URBAN_HINTS)


def normalize_cap(parsed: ParsedCap, prov: Provenance,
                  transformation_id: str = "sgl-transform-pending") -> SemanticObject:
    """ParsedCap -> SemanticObject. Guarantees 100% raw-source traceability."""
    event = EventInfo(
        id=f"evt-{parsed.identifier}",
        type=parsed.event,
        severity=parsed.severity,
        urgency=parsed.urgency,
        certainty=parsed.certainty,
    )
    location = LocationInfo(
        type="polygon" if parsed.polygon else "point",
        coordinates=parsed.polygon,
        urban=_is_urban(parsed.area_desc),
    )
    time = TimeInfo(observed_at=parsed.sent, valid_until=None)
    audit = AuditMeta(
        transformation_id=transformation_id,
        raw_source_retained=True,
        explanation_available=True,
    )
    return SemanticObject(
        event=event,
        location=location,
        time=time,
        provenance=prov,
        audit=audit,
        raw_source=parsed.raw,      # raw source always retained (section 4.1)
    )
