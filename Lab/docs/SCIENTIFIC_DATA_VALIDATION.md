# Scientific data validation

Executable checks are in tests/test_integration.py. They compare baseline API metrics to protected metrics.json, compare gallery bytes to recorded SHA-256, verify manifest counts and splits, and check every EXP003 condition's confusion counts and prediction flips against saved per-image records.

Validated targets: 1,300 primary images; 519 normal and 781 defective; 350/80/870 train/validation/test; 15 unique conditions and exactly one reference; 13,050 image-condition rows; 40 findings, 60 claims, eight structured insights and 25 defense questions. Selected NPZ arrays match their actual image/condition record and have 32×32 raw and 256×256 smoothed dimensions. Model inference is not used.

The source metrics.json rounds EXP001 AUROC to 0.99734 and threshold to 2.36771. Independent review and checkpoint_provenance.json contain more precise values; these sources are displayed separately instead of silently changing the original artifact. The source disagreement for contrast 0.70 and bootstrap-mean versus observed-delta interpretation is disclosed in Results.

Near-duplicate candidates are not labeled physical identity. High-intensity subsets are not validated foreground masks. Anomaly maps share the saved validation scale and are not probabilities. Synthetic transformations do not establish physical lighting generalization. Historical source checks are described in HISTORICAL_MIGRATION_REPORT.md. Authored explanation and software consistency checks are not new peer review or confirmatory scientific evidence.
