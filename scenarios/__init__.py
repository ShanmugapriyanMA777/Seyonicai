"""Reusable incident scenario registry package."""

from telemetry_simulator.generator import (
    STANDARD_SCENARIOS,
    UNSEEN_EVALUATION_SCENARIOS,
    ScenarioDefinition,
    materialize_scenario_telemetry,
    sync_scenario_fixtures_to_db,
)

ALL_SCENARIOS = STANDARD_SCENARIOS + UNSEEN_EVALUATION_SCENARIOS
SCENARIO_BY_KEY = {s.scenario_key: s for s in ALL_SCENARIOS}

__all__ = [
    "ALL_SCENARIOS",
    "SCENARIO_BY_KEY",
    "STANDARD_SCENARIOS",
    "UNSEEN_EVALUATION_SCENARIOS",
    "ScenarioDefinition",
    "materialize_scenario_telemetry",
    "sync_scenario_fixtures_to_db",
]
