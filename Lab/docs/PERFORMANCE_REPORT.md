# Performance report

Measured on the user's Windows development machine on 2 December 2026 (Asia/Taipei), using Lab's environment and actual local Edge. No model computation. Raw observations: runtime/qa/performance.json, idle-performance.json and startup-performance.json.

| Measurement | Observed |
|---|---|
| Cold launch | 8,784 ms including PowerShell, WMI ownership/readiness checks; browser opening disabled |
| Overview warm GET | 18.46 ms median, five requests |
| Gallery 24-image metadata GET | 21.38 ms median, five requests |
| FTS search PatchCore | 19.60 ms median, five requests |
| EXP003 result GET | 121.06 ms median; 2,330.21 ms worst of five during concurrent QA |
| Latest telemetry GET | 4.36 ms median, five requests |
| Browser content ready | Overview 398 ms; gallery 299 ms; Results plot 2,200 ms; Live resource grid 2,082 ms |
| Telemetry sample-change waits | 1,615–4,005 ms during concurrent QA; configured sampler interval 1.5 s, UI polling/real WebSocket with freshness |
| Actual connected stdout | 1,000 software lines captured; wrapper + durable ingestion 28,692 ms |
| Complete log export | 161,552 bytes, all 1,000 markers; 68.20 ms |
| Filtered log query | 14.49 ms |
| Database growth for that run | 352,256 bytes including concurrent telemetry/WAL activity |
| 18-slide snapshot | 350.14 ms including evidence/image/panel capture |
| Quiet backend CPU | Median 2.35% of one logical core across ten one-second samples; approximately 0.20% of the 12-logical-core system |
| Quiet backend RSS | Peak 89,210,880 bytes (85.08 MiB) in that sample |

The broad request/browser/log run overlapped other browser QA and protected-file hashing; its CPU observations are not an idle benchmark. Quiet sampling ran after a five-second startup settle without browser or stress activity, with telemetry and the source watcher enabled. Browser content timings wait for real DOM/plot targets, not full image/network quiescence. Five reads and ten CPU samples are local observations, not percentile guarantees or a long-duration soak.

Optimizations made from measurements: process discovery now requests basic identity first and reads CPU/RAM only for connected or approved-scope candidates; unrelated command lines remain unread. Idle outbox polling avoids rescanning acknowledged receipts when no pending events exist. Scientific data imports validate before cache replacement. Plotly loads dynamically; tables/images paginate; logs export in bounded batches; telemetry retains a bounded history.

Known costs: fsync plus synchronous HTTP delivery can backpressure very verbose wrappers. First Results load includes the large local Plotly bundle; Vite reports its size warning. Snapshot/PDF size grows with copied panels. No claim is made about future unbounded databases, every sensor, arbitrary custom decks or million-line UI rendering. Capacity guards pause intake and retain pending events rather than silently discard them.
