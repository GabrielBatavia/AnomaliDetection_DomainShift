# Backup and restore

Settings offers database-only backups and complete state bundles. All operations stay under Lab; agents cannot create, download or restore a bundle using their scoped tokens. The browser uses the local human-owner session.

## Complete state bundle

Create complete state bundle writes `backups/lab_bundle_<UTC timestamp>.zip`. It contains:

- A consistent SQLite backup at `workspace/database/lab.db`.
- `workspace/attachments`, `snapshots` and `exports`.
- Application source, migrations, tests, scripts, documentation and dependency locks under `application/` for offline recovery.
- A manifest listing each file's byte length and SHA-256. ZIP CRC verification runs before the temporary archive is renamed.

It excludes protected research repositories/datasets, tokens, Python environments, node_modules, runtime outboxes, temporary QA files and older backups. Archives may contain restricted images and private research notes; keep them local and private. They are recovery artifacts, not distributable source packages.

SQLite writes are held during capture. Attachments and snapshot evidence use immutable names. If a source file changes during packaging, creation aborts with a retry message. The current limit is 5 GiB uncompressed and 50,000 entries on restore. Larger installations require an offline file backup.

Restore workspace state first stages the entire archive under Lab/runtime. It validates the manifest, every digest, SQLite integrity, foreign keys and migration compatibility before changing current state. Absolute paths, traversal, alternate streams, case-colliding entries and reparse paths are rejected. It creates a complete recovery bundle of the current state, copies the archived mutable files, then restores SQLite using its backup API. Extra current files are retained. Application source, tokens, pending events and protected sources are not overwritten.

There is no filesystem/database transaction spanning multiple files. A power failure during the final copy can require reapplying the selected or recovery bundle. Stop producers before a deliberate rollback: retained pending events can otherwise replay onto the restored workspace. Reload browser editors afterward; their optimistic revision conflicts still apply. Test recovery on a separate copy before relying on an archive as the only copy.

For a replacement installation, recover `application/` to a Lab directory, run Setup Lab.bat to recreate dependencies, copy the ZIP into its backups directory, then restore through Settings. Reconnect the approved read-only source locations. Newly generated tokens require reconnecting agents. Do not copy the archive over a protected research directory.

## Database-only backup

The SQLite backup API writes a timestamped `.db`. Restoration validates SQLite integrity and copies through the same API. The UI creates a recovery database backup first. A database alone does not restore its matching image attachments or frozen snapshot directories; use a state bundle for complete workspace recovery.

Tests restore a generated bundle into a separate Lab-owned QA database and recover modified attachment/snapshot/export fixtures. They reject a damaged digest before modifying the destination and test unsafe paths and scoped-agent denial. No protected research artifact is a restore destination.
