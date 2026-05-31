"""InferenceEngine — type inference only (DESIGN: Inference).

Reference section 5: the AI infers the "type" of resources, not the "quantity"
(see quantity.py). Section 5.1's relation-inference table is implemented as
deterministic rules, while the AI_ extension points are made explicit.

PG perspective: AI_infer_resource_types / AI_infer_causal_relation are AI
cognitive operations. In the MVP they are realized as deterministic rule-based
implementations and can be swapped for an AI runtime under the same signature.
"""
from __future__ import annotations

from .models import InferredActions, Relation, ResourceQuantities, SemanticObject

# event type -> resource types (section 5.1 event->resource_type). No quantities.
_EVENT_RESOURCE_MAP = {
    "earthquake": ["search_and_rescue_team", "ambulance", "rescue_robot", "drone_mapping_unit"],
    "flood": ["rescue_boat", "drone_mapping_unit", "ambulance", "evacuation_bus"],
    "fire": ["fire_engine", "ambulance", "search_and_rescue_team"],
    "building_collapse": ["search_and_rescue_team", "rescue_robot", "ambulance", "crane_unit"],
    "wildfire": ["fire_engine", "drone_mapping_unit", "evacuation_bus", "helicopter"],
    "tsunami": ["evacuation_bus", "rescue_boat", "drone_mapping_unit", "ambulance"],
    "hazmat": ["hazmat_team", "ambulance", "decontamination_unit"],
}

# severity -> priority (section 5.1 severity->priority)
_SEVERITY_PRIORITY = {
    "extreme": "critical",
    "severe": "high",
    "moderate": "medium",
    "minor": "low",
    "unknown": "medium",
}

# Mass-casualty potential -> hospital query trigger (section 5.1 damage->hospital_query)
_MASS_CASUALTY_EVENTS = {"earthquake", "building_collapse", "tsunami", "hazmat"}
# Mapping needed (section 5.1 event->mapping_needed)
_MAPPING_EVENTS = {"flood", "earthquake", "building_collapse", "wildfire", "tsunami"}


def AI_infer_resource_types(event_object: SemanticObject) -> list:
    """Infer required resource "types" from the event (type only). No quantities.

    AI cognitive operation (judgment/reasoning). MVP: rule-based, swappable for an
    AI runtime.
    """
    etype = event_object.event.type.lower().replace(" ", "_")
    base = list(_EVENT_RESOURCE_MAP.get(etype, ["search_and_rescue_team", "ambulance"]))

    # Urban + high severity -> reinforce with drone mapping
    if event_object.location.urban and event_object.event.severity in ("severe", "extreme"):
        if "drone_mapping_unit" not in base and etype in _MAPPING_EVENTS:
            base.append("drone_mapping_unit")
    return base


def AI_infer_causal_relation(event_object: SemanticObject) -> list:
    """Infer relations from the event (section 5.1). Type-level relations only,
    no quantities."""
    ev = event_object.event
    etype = ev.type.lower().replace(" ", "_")
    relations: list[Relation] = []

    # location -> jurisdiction
    if event_object.location.coordinates:
        relations.append(Relation(
            kind="location_to_jurisdiction",
            subject=ev.id,
            obj="responsible_rescue_authority",
        ))

    # severity -> priority
    relations.append(Relation(
        kind="severity_to_priority",
        subject=ev.severity,
        obj=_SEVERITY_PRIORITY.get(ev.severity, "medium"),
    ))

    # damage -> hospital query (EDXL-HAVE)
    if etype in _MASS_CASUALTY_EVENTS:
        relations.append(Relation(
            kind="damage_to_hospital_query",
            subject=ev.id,
            obj="edxl_have_query",
        ))

    # event -> mapping needed
    if etype in _MAPPING_EVENTS:
        relations.append(Relation(
            kind="event_to_mapping",
            subject=ev.id,
            obj="aerial_drone_mapping",
        ))
    return relations


def infer_response(event_object: SemanticObject) -> InferredActions:
    """Section 5 infer_response — type inference + relations. Quantities stay pending."""
    # acceptance_criteria:
    #   - resource_types are AI-inferable
    #   - quantities are not estimated here (quantity.py owns that)
    types = AI_infer_resource_types(event_object)
    relations = AI_infer_causal_relation(event_object)
    return InferredActions(
        resource_types=types,
        relations=relations,
        quantities=ResourceQuantities(status="pending_human_input"),
    )


def raw_type_score(event_object: SemanticObject, types: list) -> float:
    """Uncalibrated raw confidence of type inference. Input to section 6.

    Deterministic approximation: higher certainty/severity and known mappings
    yield a higher raw score.
    """
    etype = event_object.event.type.lower().replace(" ", "_")
    known = 0.85 if etype in _EVENT_RESOURCE_MAP else 0.55
    cert_boost = {"observed": 0.10, "likely": 0.05}.get(event_object.event.certainty, 0.0)
    sev_boost = {"extreme": 0.05, "severe": 0.03}.get(event_object.event.severity, 0.0)
    return min(1.0, known + cert_boost + sev_boost)
