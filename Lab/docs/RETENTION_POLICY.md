# Storage and archival policy

Lab retains scientific records, human decisions, revisions, session events and logs. It does not silently erase old evidence to make space. Settings displays database size, free disk space, the ingestion budget and any capacity pause.

Telemetry retains the latest 7,200 samples (approximately three hours at the default 1.5-second interval). Both synchronization paths prune only acknowledged spool files, keeping at most 2,000 files and 64 MiB. The ingested event remains in SQLite after its acknowledged spool copy is pruned.

New event ingestion pauses at a 2 GiB database budget or below 256 MiB free space. The response is `deferred`; the SDK and backend synchronizer retain the event in the pending outbox and retry it later. Duplicate acknowledgements still work at capacity. The budget includes the WAL and shared-memory files, so checkpoint timing can affect reported usage. One accepted transaction may cross the limit; this is a capacity guard, not an exact byte reservation.

The SDK limits its whole outbox (pending, acknowledged, conflicts and quarantine) to 256 MiB and requires 128 MiB free space. It refuses a new emission visibly before exceeding that limit. Existing pending events, conflicts and invalid-event diagnostics are retained. A full disk cannot guarantee successful recording; callers must handle the raised error. Sequence allocation and durable file creation share the Bridge SQLite transaction lock.

Before a long project milestone, use Settings → Create complete state bundle, download it to a private local archive and retain the original. The bundle includes event and log history through its SQLite copy. Compare its SHA-256 before and after copying. Restore a copy in a separate Lab installation for a recovery drill. Do not delete pending events or scientific records as a cleanup method.

At capacity, resolve conflict/quarantine files after examining their diagnostics, verify a complete archive, free unrelated Lab-generated exports/backups only after archiving them, and restart Lab with an explicitly chosen larger `LAB_EVENT_DATABASE_BUDGET_BYTES` if the disk can support it. `LAB_OUTBOX_BUDGET_BYTES` similarly controls a producer's spool budget. No background process increases either limit. Automatic historical session deletion or transparent cold-storage replay is not implemented; the policy deliberately keeps history intact and suspends intake instead.

Software capacity tests verify deferral, duplicate acknowledgement, pending-file preservation and refusal to add another event to a full spool. Log exports stream batches rather than materializing the entire session in memory.
