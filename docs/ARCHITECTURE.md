# CHARLIEE Architecture

## Design goals

- Local-first operation with optional cloud inference.
- Provider-neutral model routing.
- Explicit separation between planning and execution.
- Persistent, inspectable memory with provenance and user controls.
- Permission-gated tools and auditable execution.
- PC host as the primary node; Android as a paired remote client.

## Logical components

1. **API Gateway:** FastAPI REST and later WebSocket endpoints.
2. **Orchestrator:** interprets requests, plans steps, routes to specialist agents.
3. **Model Router:** selects local or cloud providers based on capability, privacy, latency, cost and availability.
4. **Evaluator:** checks tool outputs and task criteria; reports uncertainty rather than claiming guaranteed correctness.
5. **Memory Engine:** conversation history, long-term memories, document knowledge and a relationship graph. Every stored fact should retain provenance and confidence.
6. **Execution Engine:** registry of narrowly scoped tools; every invocation passes policy checks.
7. **Approval Manager:** pauses consequential actions until the user confirms.
8. **Connector Manager:** manages OAuth/API integrations and revocation.
9. **Audit Engine:** records actor, requested action, scope, result and approval reference.
10. **Scheduler:** persistent scheduled jobs with pause and cancellation controls.
11. **Android Gateway:** authenticated device pairing, remote commands and notifications.

## Initial implementation sequence

1. API foundation and health/status endpoints.
2. Database models, migrations and authentication.
3. Local model adapter and provider interface.
4. Chat orchestration and evaluation.
5. Memory and document ingestion.
6. Permissions, approvals and audit events.
7. Scoped file tools, browser automation and system monitoring.
8. Android pairing and remote interface.
9. Connectors, multi-agent workflows and scheduler.
10. Security review, recovery and deployment hardening.

A feature is not complete until its implementation, failure handling and tests are present.
