# Historical migration report

The inherited importer was executed in an isolated inspection database before wiring the app. It loaded 1,300 primary images, 772 candidate similarity pairs, 15 unique EXP003 conditions, 13,050 prediction rows, 40 findings and 60 claims without warnings. A later refresh registered 141 source artifacts/documents, including code and review sources. runtime/logs/migration_report.json records the latest import.

Research journey, knowledge records, baseline/audit/photometric experiments, reviewer summaries, five research pages, an 18-slide draft briefing and an undated draft meeting were imported. Historical sessions are explicitly reconstructed. Their previously guessed precise timestamps were removed. No live terminal events were fabricated for them.

Confirmed migration defects corrected during continuation: refresh no longer deletes original findings and cascades away researcher responses; primary and excluded collection counts derive from the actual manifest; required source failure aborts before modifying cached scientific tables; partial CSV rows and mid-read changes are rejected; EXP003 totals and threshold are read from saved records.

Remaining migration work: audit every authored historical summary and experiment execution timestamp against its exact source; expand source hashes/import-version tracking; distinguish every seed paraphrase from original reviewer prose; fully cover the requested theory topics and bibliographic cross-checks. Existence of a seeded page is not evidence that every sentence passed scientific review.
