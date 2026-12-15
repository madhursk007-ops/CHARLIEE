# CHARLIEE Agent Core

## Phase 1: task planning

The authenticated `POST /api/v1/agent/plan` endpoint converts a user task into a bounded JSON plan. Each step has a risk class:

- `read_only`: inspection and analysis; no approval flag required.
- `write`: changes to files or configuration; approval required.
- `external`: messages, submissions, publishing, or other external side effects; approval required.
- `destructive`: deletion, payments, credential changes, or irreversible operations; approval required and should receive a stronger confirmation flow when execution is implemented.

The API enforces the approval flag from the risk class rather than trusting the model's response.

## Explicit limitations

Planning is not execution. This phase does not run shell commands, access files, browse websites, send messages, schedule jobs, or control Android/PC devices. The endpoint has no execution tools or approval queue. The model's plan is advisory and must be reviewed before any future execution layer acts on it.

The existing single-owner bearer-token authentication applies to the endpoint. Do not expose the service to multiple users until per-user identity and authorization are implemented.


## Permission-gated execution layer (v0.6)
- Persistent approval requests, decisions, execution results and audit events are stored in SQLAlchemy tables.
- Only tools in the explicit registry can be requested. The initial write-capable tool is notes.create.
- notes.create requires a pending approval, an explicit approve/reject decision, and a separate execute call.
- Execution is one-shot: approved requests transition to executed; repeated execution is rejected.
- Arbitrary shell, Python, filesystem, browser, network and device commands are not registered and cannot be executed by this API.
- Persistent preferences are exposed through GET/PATCH /api/v1/settings with strict allowlists.
- Notes are readable through GET /api/v1/memory/notes.
- All endpoints are behind the existing bearer-token middleware.
