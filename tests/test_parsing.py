"""TestParsing — CAP parsing/signature/forgery block (DESIGN: Tests.TestParsing)."""
import pytest

from sgl.adapters.cap import CapParseError, parse_cap
from tests.fixtures import valid_cap, valid_cap_xml


def test_parse_valid_cap_dict():
    parsed, prov = parse_cap(valid_cap())
    assert parsed.event == "earthquake"
    assert parsed.severity == "extreme"
    assert parsed.urgency == "immediate"
    assert parsed.certainty == "observed"
    assert len(parsed.polygon) == 4
    assert prov.source_authority_verified is True
    assert prov.signature_valid is True
    assert parsed.raw is not None  # raw retained


def test_parse_valid_cap_xml():
    parsed, prov = parse_cap(valid_cap_xml())
    assert parsed.event == "flood"
    assert parsed.severity == "severe"
    assert prov.source_authority_verified is True


def test_untrusted_sender_not_verified():
    parsed, prov = parse_cap(valid_cap(sender="spam@evil.com"))
    assert prov.source_authority_verified is False


def test_unsigned_message_invalid_signature():
    parsed, prov = parse_cap(valid_cap(signature_valid=False))
    assert prov.signature_valid is False


def test_missing_required_field_rejected():
    bad = valid_cap()
    del bad["msgType"]
    with pytest.raises(CapParseError):
        parse_cap(bad)


def test_missing_event_rejected():
    bad = valid_cap()
    bad["info"]["event"] = ""
    with pytest.raises(CapParseError):
        parse_cap(bad)


def test_malformed_xml_rejected():
    with pytest.raises(CapParseError):
        parse_cap("<alert><identifier>broken")


def test_unsupported_input_type_rejected():
    with pytest.raises(CapParseError):
        parse_cap(12345)
