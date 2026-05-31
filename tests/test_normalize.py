"""TestNormalize — semantic-object mapping/raw retention (DESIGN: Tests.TestNormalize)."""
from sgl.adapters.cap import parse_cap
from sgl.normalizer import normalize_cap
from tests.fixtures import valid_cap


def test_normalize_maps_cap_fields():
    parsed, prov = parse_cap(valid_cap())
    obj = normalize_cap(parsed, prov, "sgl-transform-001")
    assert obj.event.type == "earthquake"
    assert obj.event.severity == "extreme"
    assert obj.location.type == "polygon"
    assert obj.location.urban is True          # "Seoul City" -> urban
    assert obj.event.id == "evt-cap-001"


def test_raw_source_always_retained():
    parsed, prov = parse_cap(valid_cap())
    obj = normalize_cap(parsed, prov)
    assert obj.audit.raw_source_retained is True
    assert obj.raw_source is not None          # 100% raw traceability


def test_inferred_empty_after_normalize():
    parsed, prov = parse_cap(valid_cap())
    obj = normalize_cap(parsed, prov)
    assert obj.inferred.resource_types == []   # not inferred yet
    assert obj.inferred.quantities.status == "pending_human_input"


def test_non_urban_area():
    parsed, prov = parse_cap(valid_cap(area_desc="Remote mountain area"))
    obj = normalize_cap(parsed, prov)
    assert obj.location.urban is False
