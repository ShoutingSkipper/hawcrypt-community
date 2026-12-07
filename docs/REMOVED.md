# Capabilities not included

HawCrypt Community is the organisational self-assessment plus a scan of one endpoint at a time, using
HawCrypt's own TLS and SSH probes and risk model. None of the following exist in this repository, as code,
disabled routes, configuration or dependencies:

- Scanning more than one endpoint per request: ranges, lists, crawling, discovery or scheduled scans
- Third-party scanning engines, their adapters and multi-engine consensus
- DNS ownership verification, multi-tenant scan authorisation and quotas
- Source-code scanning, repository and CI/CD integrations, uploaded scanner bundles
- Cloud infrastructure discovery
- Certificate and PKI discovery
- Cryptographic asset inventory and findings, CBOM (CycloneDX) and SARIF export
- Raw scanner evidence storage and ingestion
- Scanner orchestration and worker processes
- Organisation-wide migration planning across many systems
- Continuous monitoring, re-scanning and alerting
- Business impact briefing built from technical findings
- Accounts, organisations, roles, API keys, admin, analyst triage, lead capture and audit logs
- Database, retention jobs and demo data
- Commercial APIs and licensing logic

The general recommendations in methodology 2.0.0 (for example "build a cryptographic inventory") are
advice for the reader, not features of this project.
