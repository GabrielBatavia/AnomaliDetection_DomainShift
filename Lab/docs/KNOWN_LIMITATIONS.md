# Known limitations

Updated 2 December 2026, Asia/Taipei.

- Actual invocation inside the Antigravity application was unavailable. The contributor-scoped public SDK/CLI protocol works, including offline recovery and external process monitoring. Lab does not inspect private application state or control either agent.
- Historical raw maps cover only the saved eight EXP003 image/condition cases and available AUDIT002 panels. Missing cases remain unavailable. Lab performs no model inference to fill them.
- Phases A–D and earlier experiment sessions are reconstructed from artifacts. Unknown dates and missing historical stdout stay unknown; they are not live recordings.
- Imported reviewer prose/verdicts retain their original language. Interface labels and authored explanations are English. Synthesis is distinguished from original evidence; software validation does not constitute new peer review or confirmatory experimentation.
- Monitoring cannot recover arbitrary terminal output from a process already running without the Bridge. Automatic process candidates are restricted by approved working-directory identity. Sensors unavailable through psutil/NVML are shown as unavailable. Scientific progress requires explicit events.
- The local Windows account is the trust boundary. Another process with the same OS privileges can read tokens or emulate the local UI. Scoped tokens prevent ordinary API misuse; they do not isolate a malicious same-user agent.
- Retention pauses event intake at capacity, preserves pending/conflict/quarantine data and provides complete archives. It does not transparently delete old scientific sessions or query compressed cold archives. Synchronous fsync/HTTP delivery can slow very verbose connected commands; measured throughput is in PERFORMANCE_REPORT.md.
- State bundle restoration validates everything first and creates a recovery bundle, but copying files plus SQLite is not a multi-file atomic transaction. A power loss may require reapplying a bundle. Stop producers before deliberate rollback. Code/dependencies/tokens are recovered separately; source is packaged, environments and secrets are excluded.
- Projector fit is verified for the migrated 18-slide deck at two sizes. Arbitrarily long custom slides still require editing. PDF preserves equations as readable LaTeX; the interactive browser uses KaTeX. Family/metric/axis/legend state is retained; arbitrary Plotly annotations are outside this state contract.
- Plotly is a large dynamically loaded local bundle (about 4.84 MB minified). Vite reports its chunk-size warning. React/domain typing is not uniformly strict; the test and browser contracts catch cases the current loose TypeScript settings do not.
- Full formal accessibility certification, hostile same-user penetration testing, and exhaustive combinations of every editor control are not claimed. Keyboard navigation, focus handling, responsive layouts, actual editing/conflicts and the main academic workflows were exercised.

There is no permission to start EXP004, retrain, infer, alter scientific environments, publish images or change protected sources. These are operating constraints, not unfinished execution features.
