# Architecture

Lab serves a Vite production build and FastAPI API on one loopback origin, `127.0.0.1:8421`. scripts/server.py is the server entry point; scripts/launcher.ps1 owns readiness and the recorded process identity. No public hosting, tunnel, experiment execution or process termination API exists.

Backend modules separate API routers, SQLite persistence, protected artifact adapters, migration, event projection, path security, telemetry and file observation. SQLite uses WAL, foreign keys, immediate transactions and a serialized writer lock. SQL files under backend/migrations define relational tables and FTS5. Page and presentation edits create append-only revisions and use expected_revision conflicts.

React modules separate research views, editor, live laboratory, academic workflows and maintenance. BlockNote stores structured blocks. Plotly is loaded on demand; KaTeX renders mathematical expressions with trust disabled. xterm accepts no stdin. Fonts and application assets are local.

The pure standard-library Bridge client writes atomic event spool files and maintains producer sequences in a small local SQLite file. CLI monitored execution uses psutil from Lab's environment to obtain actual PID creation time. The backend ingests idempotently, stores occurrence and ingestion times, updates projections, then broadcasts WebSocket notifications. Browser polling also recovers durable state after disconnection.

Read-only artifact roots use canonical paths, SUBST normalization and symlink/junction containment checks. Lab's configuration, environments, runtime and database are not available through the source viewer. UI writes require the local session cookie and X-Lab-UI; agent calls use scoped bearer tokens. This is a single-user OS trust boundary, not a sandbox against other code running as the same Windows user.

Snapshots serialize presentation structure and resolved evidence with a digest, copying only referenced images. PDF export uses local Edge in headless mode with escaped HTML, connected values, static plots and image copies. No pickle or model checkpoint is deserialized.
