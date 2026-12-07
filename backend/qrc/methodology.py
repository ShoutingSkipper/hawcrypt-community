"""QuantumReady assessment methodology 2.0.0: 25 questions in five weighted domains.

Copied unchanged from the QuantumReady product so both give the same score for the same
answers. Risk-flag trigger logic lives only in RISK_FLAGS below; questions carry no trigger
metadata of their own, so there is a single source of truth.
"""

ANSWERS = {
    "full": {"label": "Implemented and evidenced", "score": 100},
    "substantial": {"label": "Documented or substantially implemented", "score": 75},
    "partial": {"label": "Partially implemented", "score": 50},
    "informal": {"label": "Informal or minimally implemented", "score": 25},
    "none": {"label": "Not implemented", "score": 0},
    "unknown": {"label": "Unknown or not sure", "score": None},
    "na": {"label": "Not applicable", "score": None},
}


def _q(qid: str, text: str, help_text: str = "") -> dict:
    return {"id": qid, "text": text, "help": help_text, "weight": 1.0, "depends_on": None}


DOMAINS = [
    {"id": "CV", "name": "Cryptographic visibility", "weight": 0.25, "questions": [
        _q("CV01", "Does the organisation maintain an inventory of cryptographic assets, algorithms, protocols and their business owners?"),
        _q("CV02", "Can it identify where public-key cryptography is used across applications, endpoints, network services, identity systems and data stores?"),
        _q("CV03", "Are cryptographic libraries, HSMs, key-management services and third-party cryptographic dependencies documented?"),
        _q("CV04", "Is there visibility into TLS, VPN, SSH, email security and machine-to-machine protocol configurations?"),
        _q("CV05", "Are cryptographic keys, certificates, algorithms and protocol configurations tracked through ownership, rotation and retirement?"),
    ]},
    {"id": "IR", "name": "Infrastructure readiness", "weight": 0.25, "questions": [
        _q("IR01", "Can infrastructure components be updated to support new cryptographic algorithms without major redesign?"),
        _q("IR02", "Is there a process to assess TLS termination points, load balancers, gateways and service meshes?"),
        _q("IR03", "Are PKI, certificate authorities, identity systems and key-management platforms assessed for PQC transition compatibility?"),
        _q("IR04", "Do infrastructure vendors and cloud providers provide documented PQC roadmaps or support statements?"),
        _q("IR05", "Have legacy systems and protocol dependencies that may prevent cryptographic upgrades been identified?"),
    ]},
    {"id": "AR", "name": "Application and dependency readiness", "weight": 0.20, "questions": [
        _q("AR01", "Do engineering teams know which applications directly implement or consume cryptographic functions?"),
        _q("AR02", "Are cryptographic libraries and versions inventoried, maintained and monitored for PQC support?"),
        _q("AR03", "Are application interfaces and architectures designed to allow algorithms and key types to be changed?"),
        _q("AR04", "Do procurement and software-supply-chain processes require vendors to disclose cryptographic dependencies and PQC plans?"),
        _q("AR05", "Is there a test strategy for interoperability, performance, message-size and compatibility impacts of PQC adoption?"),
    ]},
    {"id": "DR", "name": "Data sensitivity and retention", "weight": 0.15, "questions": [
        _q("DR01", "Is sensitive data classified according to confidentiality impact and business criticality?"),
        _q("DR02", "Are retention periods and required confidentiality lifetimes defined for sensitive information?"),
        _q("DR03", "Has the organisation identified information that must remain confidential for many years?"),
        _q("DR04", "Has it identified sensitive data traversing networks or third-party services where encrypted traffic could be collected and stored?"),
        _q("DR05", "Can it prioritise systems for migration based on sensitivity, confidentiality lifetime and business impact?"),
    ]},
    {"id": "GM", "name": "Governance and migration preparedness", "weight": 0.15, "questions": [
        _q("GM01", "Has an accountable executive or programme owner been assigned PQC readiness responsibility?"),
        _q("GM02", "Is there an approved PQC transition strategy or roadmap with milestones, dependencies and funding?"),
        _q("GM03", "Are quantum-related cryptographic risks included in enterprise risk management and security governance?"),
        _q("GM04", "Do vendor and procurement reviews ask about crypto-agility, PQC support and transition timelines?"),
        _q("GM05", "Is there a plan to pilot, validate and monitor PQC-enabled solutions before broad deployment?"),
    ]},
]

LOW = ["none", "informal", "unknown"]
YES = ["full", "substantial", "partial"]

# Each rule: {"any": [conditions]} or {"all": [...]}; a condition is {"q": id, "in": answers}
# or a nested rule. `why` is shown to the user next to the flag.
RISK_FLAGS = [
    {"id": "CRYPTO_INVENTORY_UNKNOWN", "severity": "high",
     "title": "Cryptographic inventory unknown",
     "when": {"any": [{"q": "CV01", "in": LOW}, {"q": "CV02", "in": LOW}]},
     "why": "You indicated no reliable inventory of cryptography or of where public-key algorithms are "
            "used (CV01 or CV02). Migration cannot be planned for assets nobody has found."},
    {"id": "LONG_LIVED_SENSITIVE_DATA", "severity": "high",
     "title": "Long-lived sensitive data without a transition plan",
     "when": {"any": [{"all": [{"q": "DR03", "in": YES}, {"q": "GM02", "in": LOW}]},
                      {"q": "DR03", "in": ["unknown"]}]},
     "why": "Data that must stay confidential for years is exposed to harvest-now-decrypt-later, and "
            "either no PQC roadmap exists (GM02) or nobody knows which data that is (DR03)."},
    {"id": "NO_CRYPTO_AGILITY_PLAN", "severity": "high",
     "title": "No crypto-agility",
     "when": {"any": [{"q": "AR03", "in": LOW}, {"q": "IR01", "in": LOW}]},
     "why": "Applications or infrastructure cannot change algorithms without major redesign "
            "(AR03 or IR01). Every migration becomes a project of its own."},
    {"id": "THIRD_PARTY_CRYPTO_DEPENDENCY_UNKNOWN", "severity": "medium",
     "title": "Third-party cryptographic dependencies unknown",
     "when": {"any": [{"q": "CV03", "in": ["none", "unknown"]}, {"q": "AR04", "in": ["none", "unknown"]},
                      {"q": "IR04", "in": ["none", "unknown"]}]},
     "why": "Libraries, vendors or cloud providers are not asked about their cryptography or PQC "
            "plans (CV03, AR04 or IR04). Their timelines will constrain yours."},
    {"id": "NO_PQC_OWNER", "severity": "medium",
     "title": "No accountable PQC owner",
     "when": {"any": [{"q": "GM01", "in": LOW}]},
     "why": "No executive or programme owner is accountable for PQC readiness (GM01)."},
    {"id": "LEGACY_PROTOCOL_DEPENDENCY", "severity": "medium",
     "title": "Legacy protocol dependencies not identified",
     "when": {"any": [{"q": "IR05", "in": ["none", "unknown"]}, {"q": "CV04", "in": ["none", "unknown"]}]},
     "why": "Legacy systems or protocol configurations (TLS, VPN, SSH) have not been identified "
            "(IR05 or CV04). These are the usual blockers to upgrading algorithms."},
]

RECOMMENDATIONS = {
    "CV": "Build a cryptographic inventory (CBOM) with owners, starting with internet-facing TLS and SSH endpoints and the PKI.",
    "IR": "Assess TLS termination points, PKI, HSM/KMS and vendors for PQC support; ask providers for written roadmaps.",
    "AR": "Inventory cryptographic libraries per application and put algorithm choices behind a configurable provider layer.",
    "DR": "Define confidentiality lifetimes for sensitive data and map which systems carry it over networks.",
    "GM": "Appoint an accountable owner, approve a funded roadmap and add PQC questions to vendor reviews.",
}

METHODOLOGY = {
    "version": "2.0.0",
    "question_bank_version": "2.0.0",
    "scoring_rules_version": "2.0.0",
    "standards_mapping_version": "2026-10",  # FIPS 203/204/205, NIST IR 8547
    "answers": ANSWERS,
    "domains": DOMAINS,
    "bands": [(20, "Initial"), (40, "Developing"), (60, "Intermediate"), (80, "Advanced"), (100, "Mature")],
    "coverage": {"overall_min": 0.80, "domain_min": 0.50},
    "na_min_justification": 10,
    "risk_flags": RISK_FLAGS,
    "recommendations": RECOMMENDATIONS,
}


def get_methodology(version: str | None = None) -> dict:
    """Only methodology 2.0.0 ships with the Community edition."""
    if version not in (None, METHODOLOGY["version"]):
        raise KeyError(f"Unknown methodology version {version}")
    return METHODOLOGY
