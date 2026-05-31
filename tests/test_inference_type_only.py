"""TestInferenceTypeOnly — type output + no standalone AI quantity estimation.

DESIGN: Tests.TestInferenceTypeOnly. Reference section 5, section 13
(AI standalone quantity: 0 cases).
"""
import ast
import inspect

import sgl.inference as inference
import sgl.quantity as quantity
from sgl.adapters.cap import parse_cap
from sgl.inference import infer_response
from sgl.normalizer import normalize_cap
from tests.fixtures import valid_cap


def _obj(**kw):
    parsed, prov = parse_cap(valid_cap(**kw))
    return normalize_cap(parsed, prov)


def test_earthquake_resource_types():
    actions = infer_response(_obj(event="earthquake"))
    assert "search_and_rescue_team" in actions.resource_types
    assert "ambulance" in actions.resource_types


def test_flood_resource_types():
    actions = infer_response(_obj(event="flood", severity="Severe"))
    assert "rescue_boat" in actions.resource_types
    assert "drone_mapping_unit" in actions.resource_types


def test_inference_produces_no_quantities():
    actions = infer_response(_obj())
    # inference does not produce quantities — must remain pending
    assert actions.quantities.status == "pending_human_input"
    assert actions.quantities.values == {}


def test_causal_relations_type_level_only():
    actions = infer_response(_obj(event="earthquake"))
    kinds = {r.kind for r in actions.relations}
    assert "severity_to_priority" in kinds
    assert "damage_to_hospital_query" in kinds      # mass casualty
    assert "event_to_mapping" in kinds
    # relation objects have no quantity field (type level)
    for r in actions.relations:
        assert not hasattr(r, "quantity")


def test_quantity_module_has_no_ai_function():
    """Section 5 enforcement: the quantity module must contain no AI_ functions."""
    ai_funcs = [n for n in dir(quantity) if n.startswith("AI_")]
    assert ai_funcs == [], f"AI path found in quantity module: {ai_funcs}"


def test_quantity_source_has_no_ai_calls():
    """Verify via AST that no AI_ call appears in quantity.py source."""
    src = inspect.getsource(quantity)
    tree = ast.parse(src)
    calls = [n.func.id for n in ast.walk(tree)
             if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
    ai_calls = [c for c in calls if c.startswith("AI_")]
    assert ai_calls == [], f"AI call found in quantity: {ai_calls}"


def test_inference_ai_functions_are_type_only():
    """inference's AI_ functions return only a list of resource 'types'."""
    types = inference.AI_infer_resource_types(_obj())
    assert isinstance(types, list)
    assert all(isinstance(t, str) for t in types)
