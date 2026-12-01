# Event contract v1.0

Authoritative definitions are backend/app/schemas/events.py. Each envelope requires event_id, session_id, producer_id, sequence, occurred_at (timezone required), agent, event_type and a type-specific payload. IDs and strings are bounded. Timestamps normalize to UTC. Metric values must be finite; progress cannot exceed a known positive total. AUROC reporting requires nonzero counts for at least two classes.

Supported events: session.started, session.heartbeat, session.completed, session.failed, session.interrupted; task.created, task.updated; process.started, process.exited; log.received; experiment.progress; metric.recorded; artifact.created, artifact.verified; page.created, page.updated; finding.created; claim.proposed; decision.proposed; error.reported and warning.reported.

Page updates require expected_revision. Artifact paths resolve within approved roots. Existing independent review findings cannot be replaced by agent findings. Decision events only propose; they cannot approve. Metric events are reported telemetry and do not alter verified scientific result tables.

Events persist before synchronization and deduplicate by event_id. Sequence information is retained even when arrival order differs. Replay returns original payload proposals, including revision-conflicting contributions. Occurrence time and ingestion time are distinct. A missing heartbeat marks a captured session stale; it does not prove that its process exited.

Task events project into session_tasks using occurrence-time reconciliation. Claim proposals project into proposed_claims in the unapproved proposed state, separate from the immutable reviewer claim matrix. Migration 002 introduces those tables. A proposed claim does not become accepted scientific evidence merely by being ingested.
