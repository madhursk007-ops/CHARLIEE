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

## OpenUltron-inspired integration boundary

CHARLIEE adopts compatible architectural ideas rather than embedding or forking the OpenUltron runtime. The current CHARLIEE service is hosted on Render; OpenUltron's local desktop control, wake-word pipeline, screen reader and Ollama process require a trusted machine-side host and cannot safely run inside the public web service.

The first integration slice adds an OpenAI-compatible OpenRouter adapter as an optional cloud fallback:
- OpenAI remains the primary cloud provider.
- OpenRouter is used only when CLOUD_FALLBACK_ENABLED=true and both OPENROUTER_API_KEY and OPENROUTER_MODEL are configured.
- Fallback replies identify openrouter as their provider.
- Fallback is disabled by default; it may incur provider charges depending on the selected model.
- The local Ollama provider remains a separate explicit choice. A localhost Ollama URL on Render points to the Render container, not the user's Android phone or PC.

Future machine-side features should use a separately authenticated, outbound-connected device agent with narrow capabilities. Do not expose a raw shell, arbitrary browser control or unrestricted filesystem access through the public API.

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
