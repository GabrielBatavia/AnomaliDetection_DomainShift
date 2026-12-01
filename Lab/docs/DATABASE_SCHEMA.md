# Database schema

DDL is versioned in backend/migrations. 001 is the inherited foundation; 002 adds contributor proposals/tasks; 003 adds editable theory revisions; 004 adds parent process PID/create_time; 005 adds experiment proposals and their revision history. Migrations are recorded in schema_migrations. A failing migration rolls back its changes. Foreign keys and WAL are enabled per connection.

| Group | Tables |
|---|---|
| Workspace | research_pages, page_revisions: versioned structured blocks, hierarchy, archive state and authors |
| Scientific cache | dataset_collections, dataset_images, dataset_similarity_pairs, experiments, exp001_validation_scores, exp003_conditions, exp003_per_image_predictions, statistics bundles, raw_anomaly_map_refs |
| Knowledge | research_journeys, theory_concepts, theory_revisions, methodology_stages, literature_entries, historical_phase_benchmarks |
| Governance | review_findings, finding_responses, review_claims, proposed_claims, review_insights, review_qa, research_decisions, experiment_proposals, experiment_proposal_revisions |
| Monitoring | agent_sessions, events, processes, session_tasks, log_entries, live_metrics, telemetry_samples, activity_feed |
| Academic | presentations, slides, presentation_revisions, snapshots, meetings, meeting_revisions |
| System | integration_identities, app_settings, schema_migrations, search_index (FTS5) |

Events deduplicate on event_id and reject reuse of a session/producer sequence by another event. Scientific predictions are keyed by condition/image identity. Processes retain record ID, PID/create_time, parent PID/create_time, session and observed exit. occurred_at and ingested_at remain separate UTC fields.

Source-cache tables are not writable through workspace forms. Import refresh validates split and prediction completeness before mutation, preserves original reviewer evidence/responses, human pages/theory/meetings and workspace proposals. Proposals do not replace imported experiment evidence or create measured result values. Revision-sensitive edits use expected_revision and transactions.

Settings provides consistent SQLite backups and checksummed state bundles. Restore tests use separate QA databases. Telemetry has row retention; event intake has a disk budget. See BACKUP_AND_RESTORE.md and RETENTION_POLICY.md for exact behavior and recovery limits.
