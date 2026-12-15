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
