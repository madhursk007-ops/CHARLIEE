# CHARLIEE Memory Core

## Phase 1: conversation memory

- Conversations and messages are stored through SQLAlchemy.
- SQLite is the default development database.
- PostgreSQL URLs are supported through psycopg.
- Chat requests can continue an existing conversation by passing its ID.
- The API exposes list, read, delete-one, and clear-all conversation endpoints.
- Only the authenticated single-owner workspace is currently supported.

## Privacy and current limitations

The current access-token middleware authenticates a single owner token; it is not yet multi-user identity. Memory records therefore use a single owner scope. Do not expose this deployment to multiple users until proper user accounts and per-user authorization are implemented.

Render's free web-service filesystem is ephemeral. SQLite data on that filesystem can be lost on restart or redeploy. For durable hosted memory, configure a managed PostgreSQL database and set DATABASE_URL in the API service. Do not claim persistent durability until that database is connected and tested.

Deleting a conversation deletes its messages. The clear-memory endpoint permanently deletes all conversation records for the current owner. The API requires the existing access-token middleware.
