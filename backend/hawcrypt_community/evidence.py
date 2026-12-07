"""Builder for findings in the unified evidence model (dossier section 9).

Every scanner adapter produces findings through `make_finding`, so all of them carry the
same provenance fields and pass through the same risk model.
"""

from __future__ import annotations

from . import pqc


def make_finding(*, asset: dict, category: str, component: str, observation: str, algorithm: str,
                 purpose: str, observation_type: str, source_type: str, cls: pqc.Classification,
                 confidence: str, rationale: str, method: str, scanner_name: str, scanner_version: str,
                 adapter_version: str | None = None, rule_id: str | None = None,
                 rule_version: str | None = None, params: dict | None = None,
                 network_location: dict | None = None, source_location: dict | None = None,
                 algorithm_family: str | None = None) -> dict:
    assert purpose in pqc.PURPOSES, purpose
    assert observation_type in pqc.OBSERVATION_TYPES, observation_type
    assert confidence in pqc.CONFIDENCE, confidence
    # Unknown purpose never gets a target, whatever the classifier returned.
    target = cls.pqc_target if purpose != "unknown" else None
    return {
        "category": category,
        "component": component,
        "observation": observation,
        "algorithm": algorithm,
        "algorithm_family": algorithm_family,
        "purpose": purpose,
        "key_parameters": params or {},
        "observation_type": observation_type,
        "source_type": source_type,
        "network_location": network_location,
        "source_location": source_location,
        "scanner_name": scanner_name,
        "scanner_version": scanner_version,
        "adapter_version": adapter_version,
        "rule_id": rule_id,
        "rule_version": rule_version,
        "discovery_method": method,
        "confidence": confidence,
        "confidence_rationale": rationale,
        "risk_model_version": pqc.RISK_MODEL_VERSION,
        "quantum_risk": cls.risk,
        "quantum_relevance": cls.relevance,
        "pqc_target": target,
        "mapping_basis": cls.mapping_basis if target else None,
        "migration_blockers": list(cls.blockers),
        "priority": pqc.priority(cls.risk, asset.get("criticality", "medium"),
                                 asset.get("exposure", "external"),
                                 asset.get("data_sensitivity", "medium"), confidence),
        "recommended_action": cls.action,
    }
