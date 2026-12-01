# API reference

Interactive typed routes are exposed at `/docs`; `/openapi.json` is the machine-readable contract. Base URL is `http://127.0.0.1:8421`. GET requests read approved local data. Browser writes require the UI cookie and `X-Lab-UI: 1`; CLI writes use `Authorization: Bearer <scoped token>`.

| Route group | Operations |
|---|---|
| /api/health, /overview, /settings | Service identity, current research and maintenance status |
| /api/dataset | Summary, paginated images, metadata, image bytes and similarity candidates |
| /api/results | EXP001 baseline, EXP002 photometrics, EXP003 conditions and image-level predictions |
| /api/inspector/images/{id} | Selected condition, stored maps and reconstructed deterministic previews |
| /api/journey, /theory, /methodology, /literature, /experiments | Historical and scientific registries |
| /api/pages | Create, list, revision-safe PATCH, duplicate, archive, reorder, revisions, restore, attachments |
| /api/review, /decisions | Immutable review records, separate responses, decision proposals and human status transitions |
| /api/live | Typed event ingestion, sessions, producer-sequence replay, logs, exports, measured telemetry and activity |
| /api/presentations, /snapshots | Revision-safe slides, frozen evidence and image digests, static PDF export |
| /api/meetings | Revision-safe logbook records and history |
| /api/artifacts, /search, /backups | Approved source previews, FTS5 search and owner-only database maintenance |

PATCH pages, presentations and meetings require `expected_revision`. HTTP 409 preserves the current server record and requires intentional conflict handling. Invalid event payloads return 422; accepted duplicate event IDs return `duplicate`. Agent tokens cannot call human decision actions or restore databases.

There are no execute-command, arbitrary Python, train, infer, experiment-start, process-kill or agent-control routes.
