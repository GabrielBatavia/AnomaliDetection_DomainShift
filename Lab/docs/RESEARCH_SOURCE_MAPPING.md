# Research source mapping

The detailed inventory is RESEARCH_ARTIFACT_INVENTORY.md. The importer is backend/app/services/migration.py; approved roots are in core/config.py. Source registry entries include canonical root ID, relative path, logical type, hash when bounded, size and status.

| Canonical record | Protected source |
|---|---|
| Dataset | data/manifests/dataset_manifest.csv; data/splits/train.csv, validation.csv, test.csv; outputs/data_audit; outputs/audit002 |
| EXP001 | experiments/001_patchcore_baseline: metrics.json, threshold.json, validation_scores.csv, predictions.csv, config.yaml |
| AUDIT002 | outputs/audit002 and experiments/002_baseline_reproduction |
| EXP002 | experiments/003_photometric_bias_analysis: image statistics and statistical tables |
| EXP003 | experiments/004_illumination_shift_stress_test: condition_metrics.csv, per_image_predictions.csv, checkpoint_provenance.json, confidence intervals and selected maps |
| REVIEW001 | independent_review/reports, tables and evidence; original claims/findings CSVs remain protected |
| Phases A/B | MIMII deep-learning repository; AI_Research classical baseline and G11 artifacts |
| Phase D | mvtec_docs and mvtec_experiments roots |

The physical `004_` prefix is EXP003, not an executed EXP004. Dataset collection summaries now derive counts from the source manifest. The gallery intentionally includes only casting_512x512; casting_data is documented as excluded. Human-readable theory, journey, insight/Q&A and presentation summaries are authored seed content with source references, not verbatim reimports of every original report. Full historical fact/date auditing remains open.
