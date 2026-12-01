# Database schema

The authoritative DDL is backend/migrations/001_initial.sql. Application data lives in workspace/database/lab.db. QA databases live under runtime/tests. Foreign keys and WAL are enabled per connection.

Core groups:

| Group | Tables and purpose |
|---|---|
| Workspace | research_pages, page_revisions: structured blocks, hierarchy, archive state, author and optimistic revision counter |
| Scientific cache | dataset_collections, dataset_images, dataset_similarity_pairs, experiments, exp001_validation_scores, exp003_conditions, exp003_per_image_predictions, statistics bundles, raw_anomaly_map_refs |
| Knowledge | research_journeys, theory_concepts, methodology_stages, literature_entries, historical_phase_benchmarks |
| Review and governance | review_findings, finding_responses, review_claims, review_insights, review_qa, research_decisions |
| Monitoring | agent_sessions, events, processes, log_entries, live_metrics, telemetry_samples, activity_feed |
| Academic | presentations, slides, presentation_revisions, snapshots, meetings, meeting_revisions |
| System | integration_identities, app_settings, schema_migrations, search_index (FTS5) |

Events deduplicate on event_id. Per-image scientific predictions use `(condition_id,image_id)`. Processes use a stable record identifier plus PID/create_time; exit updates additionally require the matching session. Occurred_at and ingested_at are separate fields.

Protected research data is cached in SQLite for display, never edited by workspace forms. Refresh preserves existing reviewer responses and user pages. Before changing relational constraints, test both migration and refresh against a copied QA database.
