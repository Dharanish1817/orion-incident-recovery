# ORION v2: incident diagnosis and approved recovery simulation

This research branch keeps the original PostgreSQL prototype intact. The new API uses an isolated SQLite ledger for reproducible experiments. It never invokes a real service restart, shell command, network scan or recovery action. Do not expose this local demo on the Internet. Approval uses a configured shared local token, not enterprise identity or production RBAC.

## Architecture
Incident evidence -> collector -> metric specialist -> log specialist -> historical runbook retrieval -> synthesis -> verifier -> immutable proposed diagnosis -> human approval -> transactional simulated action record. Each stage is a deterministic specialist function; LangGraph optionally orchestrates them. No LLM has been trained or evaluated by this version. Historical retrieval uses word overlap over a small curated runbook corpus plus previously simulated cases; it is not neural RAG. The read-only MCP interface is optional; it cannot approve or execute recovery.

## Run
Install Python 3.11 and `pip install -r requirements-v2.txt`. Set ORION_APPROVAL_TOKEN to a local secret and optionally ORION_LANGGRAPH=1. Run `uvicorn orion_v2.api:app --host 127.0.0.1 --port 8000`, then open /docs. Submit a demo-worker incident with logs ["oom killed"] and metrics {"memory_pct":95,"error_rate":0.3}. Diagnose, approve with X-Approval-Token, then simulate with the same token and explicit confirmation. The ledger records no actual system change. Repeated simulation requests are idempotent.

Run `python -m pytest -q orion_v2`; run `python -m orion_v2.benchmark` and `python -m orion_v2.benchmark --graph --output results/langgraph.json` for measured accuracy, latency, and false positive rate. The 64 synthetic scenarios deliberately align with configured rules and include healthy, partial-evidence, contradictory and low-error cases. Do not generalize results to production. Compare graph overhead separately from model quality.

Optional Docker monitoring: set ORION_APPROVAL_TOKEN and GRAFANA_ADMIN_PASSWORD, then `docker compose -f compose.v2.yaml up --build`. Grafana at localhost:3000 has a provisioned Prometheus data source. Query orion_v2_diagnoses_total, orion_v2_diagnosis_seconds_bucket, or orion_v2_simulations_total. No custom Grafana dashboard is included. Containers and real telemetry still need runtime verification.

Optional MCP: `python -m orion_v2.mcp_server` (stdio, read-only).
