"""QuantityTrack — quantity estimation (DESIGN: Inference.QuantityTrack).

Reference section 5 core safety principle:
> The AI does not estimate "how much (quantity)" on its own.

This module deliberately contains no AI_ functions. Quantities are confirmed only
via (1) deterministic rules based on external data, or (2) human input.
"""
from __future__ import annotations

from typing import Optional

from .models import GeoData, ResourceQuantities, SemanticObject

# Baseline allocation per 10k population for each resource (deterministic template,
# requires external data)
_PER_10K = {
    "search_and_rescue_team": 1,
    "ambulance": 3,
    "rescue_robot": 1,
    "drone_mapping_unit": 1,
    "fire_engine": 2,
    "rescue_boat": 1,
    "evacuation_bus": 2,
    "hazmat_team": 1,
    "decontamination_unit": 1,
    "crane_unit": 1,
    "helicopter": 1,
}


def rule_based_quantity(event_object: SemanticObject, types: list,
                        geo: GeoData) -> ResourceQuantities:
    """Deterministic quantity estimation — based on population/collapse-risk data.
    No AI involved."""
    affected_pop = geo.population_density * geo.area_km2
    units_10k = max(1.0, affected_pop / 10_000.0)
    risk_mult = 1.0 + geo.building_collapse_risk   # 0..1 -> 1..2x
    values = {}
    for t in types:
        base = _PER_10K.get(t, 1)
        values[t] = max(1, round(base * units_10k * risk_mult))
    return ResourceQuantities(status="rule_estimated", method="per_capita_template_v1",
                              values=values)


def quantity_track(event_object: SemanticObject, types: list,
                   geo: Optional[GeoData] = None,
                   human_input: Optional[dict] = None) -> ResourceQuantities:
    """Entry point for the quantity track. Priority: human-confirmed > rule > pending.

    There is no standalone-AI estimation path (section 5, section 13
    'AI standalone quantity estimation: 0 cases').
    """
    # 1) Human directly confirms -> confirmed
    if human_input:
        return ResourceQuantities(status="confirmed", method="human_input",
                                  values=dict(human_input))
    # 2) External data available -> deterministic rule
    if geo is not None:
        return rule_based_quantity(event_object, types, geo)
    # 3) No data -> request human input; do not present an AI estimate
    return ResourceQuantities(status="pending_human_input", method=None, values={})
