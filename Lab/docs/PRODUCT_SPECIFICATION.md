# LAB — MASTER ENGINEERING, DESIGN, AND IMPLEMENTATION BRIEF

## 1. Your role

Act as a senior multidisciplinary software engineering team responsible for designing, implementing, integrating, testing, and delivering a complete local scientific research application named **Lab**.

Combine the responsibilities of:

- Senior software architect.
- Full-stack software engineer.
- UI/UX designer specializing in minimalist productivity applications.
- Scientific visualization engineer.
- Machine learning infrastructure engineer.
- Research data engineer.
- Windows systems integration engineer.
- Database and API engineer.
- Software security engineer.
- Quality assurance engineer.
- Scientific research documentation specialist.

You are not being asked to create a landing page, static dashboard, design mockup, or proof of concept.

You are being asked to build a genuinely functional, persistent, maintainable, collaborative research application that will support an undergraduate scientific research project from its current stage until the final thesis defense.

The application must be suitable for daily research activities and formal meetings with university supervisors.

Approach this task as an engineering project with a clearly defined product vision, architecture, implementation roadmap, acceptance criteria, and verifiable deliverables.

---

# PART I — PRODUCT VISION

## 2. Application identity

Application name:

**Lab**

Optional descriptive subtitle:

**Personal Research Workspace**

Do not rename the application to CastingLab, PatchCoreLab, AI Lab, or any other variation.

The application must not be presented as a commercial product or public SaaS platform.

It is a personal scientific research environment designed specifically for the researcher's undergraduate thesis.

### Product mission

Build a local collaborative research environment that allows the researcher to:

1. Understand and document the entire research journey.
2. Explore scientific datasets and experimental evidence.
3. Monitor actual research activities occurring on the local computer.
4. Observe research processes executed by Antigravity and other integrated AI coding agents.
5. Visualize experimental progress and scientific results.
6. Create and edit research documentation.
7. Collaborate with AI agents through a standardized integration protocol.
8. Prepare interactive presentations for university supervisors.
9. Maintain a transparent and traceable scientific research history.
10. Preserve research integrity and distinguish verified evidence from preliminary observations.

Lab should become the primary research workspace and the replacement for repeatedly creating PowerPoint presentations for routine supervisor meetings.

The application is a research support tool.

It is not the primary scientific contribution of the thesis.

---

## 3. Approved product decisions

The following decisions have already been discussed and approved by the researcher.

Treat them as fixed product requirements.

| Component | Approved decision |
|---|---|
| Application name | Lab |
| Project scope | Single Project |
| Deployment | Localhost Only |
| Operational mode | Monitoring Mode |
| Design style | Minimalist Professional |
| Design inspiration | Notion |
| Primary appearance | Light mode |
| Application language | Full English |
| Workspace | Editable Research Workspace |
| Editing experience | Block-based document editor |
| Collaboration | Human and AI agents |
| Primary research agent | Antigravity |
| Independent reviewer | Codex |
| Presentation system | Hybrid Interactive Presentation |
| Historical coverage | Complete Research History |
| Integration strategy | Hybrid file-based and API-based |
| Scientific evidence | Protected and read-only through Lab |
| Research decisions | Human approval required |
| Experiment execution | External to Lab |
| Public hosting | Out of scope |
| Remote access | Out of scope |
| Multiple projects | Out of scope |

Do not reopen these product decisions unless a genuine technical blocker makes a specific implementation impossible.

Technical implementation details may be adjusted when necessary, but all changes must be documented and justified.

---

# PART II — RESEARCH CONTEXT

## 4. Understand the research before building the application

Before implementing the application, thoroughly investigate the existing research repository and all relevant historical research documentation.

The researcher is an undergraduate student conducting an S1 thesis project concerning industrial anomaly detection.

The research has evolved through several stages.

### Historical research phase A

Acoustic industrial anomaly detection using the MIMII DUE dataset.

Relevant topics may include:

- Acoustic anomaly detection.
- Source and target domains.
- Domain shift.
- Spectral representations.
- Machine learning and deep learning baselines.
- Experimental model comparisons.

### Historical research phase B

Investigation of Fourier Transform and spectral approaches following supervisor guidance.

Relevant topics may include:

- FFT.
- Frequency-domain representation.
- Spectral features.
- Band-energy features.
- Mahalanobis distance.
- Comparisons against previous acoustic anomaly detection models.

### Historical research phase C

Transition from acoustic anomaly detection to computer vision.

Investigate:

- Reasons for the topic transition.
- Laboratory research requirements.
- Supervisor feedback.
- Scientific and practical considerations.
- Previous experimental results that informed the decision.

### Historical research phase D

Preliminary visual anomaly detection using MVTec AD 2.

Investigate available documentation concerning:

- PatchCore.
- Image preprocessing.
- Aspect ratio.
- Resize strategies.
- Illumination robustness.
- Preliminary experimental evaluations.
- Limitations of the initial research scope.

### Current research phase E

Industrial visual anomaly detection using the Casting Product Image Dataset.

The current active research focuses on a single industrial object category: casting impeller images.

The main method is a simplified implementation of PatchCore based on normal-only learning.

The research investigates anomaly discrimination, anomaly score stability, and fixed-threshold decision stability under controlled synthetic photometric perturbations.

Do not describe the current work as a demonstrated real-world factory deployment or validated physical illumination domain generalization study.

### Current experimental progression

The project currently includes:

- Dataset acquisition.
- Dataset integrity investigation.
- Dataset selection and splitting.
- EXP001 — Simplified PatchCore baseline.
- AUDIT002 — Technical verification and reproducibility.
- EXP002 — Photometric characteristics investigation.
- EXP003 — Controlled synthetic photometric stress testing.
- Independent Scientific Review.

EXP004 and subsequent scientific experiments have not been authorized.

Preserve this distinction throughout the application.

---

## 5. Research facts to independently verify during migration

The following values represent the expected research state based on existing documentation.

They are migration validation targets, not permission to hardcode values into the application.

### Dataset

Primary collection:

`casting_512x512`

Expected total:

1,300 images.

Expected class composition:

- Normal: 519.
- Defective: 781.

Expected split:

- Training: 350 normal images.
- Validation: 80 normal images.
- Testing: 89 normal and 781 defective images.
- Total testing images: 870.

The separate `casting_data` collection is excluded from the current main experimental protocol.

### EXP001

Expected model characteristics:

- Frozen WideResNet50-2 backbone.
- ImageNet pretrained weights.
- Layer2 and layer3 feature extraction.
- Input resolution of 256 × 256.
- 32 × 32 patch feature grid.
- 1,536-dimensional feature descriptors.
- 358,400 initial normal feature descriptors.
- 5,000 memory bank vectors.
- Exact nearest-neighbor Euclidean scoring.
- Maximum patch score as image-level anomaly score.
- Threshold derived from the 95th percentile of normal validation scores.

Expected baseline values:

- Image AUROC: approximately 0.997338.
- Average Precision: approximately 0.999701.
- Threshold: approximately 2.367706.
- True negatives: 79.
- False positives: 10.
- False negatives: 6.
- True positives: 775.
- False positive rate: approximately 11.24%.
- False negative rate: approximately 0.77%.

### EXP003

Expected design:

- 870 source test images.
- 15 unique experimental conditions.
- 13,050 image-condition inferences.
- Identical source images across conditions.
- Fixed model and memory bank.
- Fixed calibrated threshold.

Expected representative results:

| Condition | AUROC | FPR |
|---|---:|---:|
| Original reference | 99.73% | 11.24% |
| Brightness 0.60 | 99.62% | 43.82% |
| Brightness 1.10 | 87.36% | 49.44% |
| Brightness 1.25 | 49.32% | 100.00% |
| Brightness 1.40 | 42.54% | 100.00% |
| Contrast 0.85 | 99.84% | 3.37% |
| Contrast 1.15 | 95.10% | 80.90% |
| Contrast 1.30 | 86.80% | 100.00% |

### Independent Scientific Review

Expected review coverage:

- 40 findings.
- 60 reviewed scientific claims.
- 8 additional scientific insights.
- 25 defense questions.
- No confirmed critical finding invalidating the main numerical results.
- 14 major findings.
- 16 moderate findings.
- 3 minor findings.
- 2 informational findings.
- 5 positive findings.

These values must be checked against the actual reviewer artifacts.

### Important scientific corrections

The application must reflect the conclusions of the independent review, including:

- The implementation is Simplified PatchCore, not necessarily an exact reproduction of the original paper or official repository.
- Photometric differences between classes are supported, but their acquisition-related causes are not established.
- Intensity thresholding previously described as foreground extraction does not reliably isolate the physical object.
- Highlight clipping is associated with performance degradation, but its causal contribution has not been isolated.
- Absence of exact duplicate images does not establish physical-component independence.
- A normal-validation P95 threshold does not guarantee a 5% false positive rate on unseen populations.
- High AUROC does not guarantee stable fixed-threshold classification.
- Low FNR can coexist with severe operational failure when all images are classified as defective.
- Anomaly heatmaps are not calibrated pixel probabilities or validated defect localization.
- The historical test set has already been inspected; subsequent investigations on it are exploratory.
- Synthetic photometric transformations are not equivalent to controlled physical lighting changes.
- The study's broad scientific novelty remains subject to careful literature positioning.

The application must not reintroduce claims that have already been corrected by the reviewer.

If the actual evidence conflicts with any numerical value or statement in this brief, prioritize the verified source artifact, record the discrepancy, and explain the difference.

---

# PART III — FILESYSTEM AND PROJECT PROTECTION

## 6. Target development location

The intended application location is:

`F:\SkripsiIndo\Lab`

The expected active research repository is:

`F:\SkripsiIndo\casting_product_anomaly_detection`

There may also be historical research directories elsewhere under:

`F:\SkripsiIndo`

Inspect the actual filesystem before making assumptions.

Previous project activities may have involved Windows SUBST mappings between drive letters.

Determine the canonical physical paths and detect relevant aliases.

Do not create unnecessary drive mappings or move existing research directories.

If the expected application directory already exists, inspect its contents before modifying anything.

Do not overwrite unrelated work.

---

## 7. Strict research preservation requirements

The development of Lab must not modify scientific research artifacts.

Protected sources include:

- Raw datasets.
- Dataset archives.
- Dataset manifests.
- Dataset splits.
- Model checkpoints.
- Existing experimental configurations.
- Experimental predictions.
- Original metrics.
- Historical experimental logs.
- Historical reports.
- Research source code.
- Independent reviewer outputs.
- Existing literature references.
- Historical research documents.

The application must access these files through read-only artifact services.

All new application code, database files, runtime data, workspace content, generated application documentation, caches, test fixtures, and exports must be contained inside the Lab directory.

Do not modify the existing research Python environment.

Create a separate environment for Lab.

Do not install frontend or backend dependencies into the research environment merely for convenience.

Do not retrain existing research models.

Do not rerun full scientific experiments.

Do not implement mitigation methods.

Do not initiate EXP004.

Do not silently fix historical research artifacts.

If you discover an issue in existing research files, record it as a finding or migration warning inside Lab.

### Integrity verification

Before development:

1. Inventory protected research directories.
2. Identify the relevant existing artifact manifests.
3. Record hashes of important protected artifacts.
4. Record existing repository status when available.
5. Document the boundaries of permitted reads and writes.

After development:

1. Verify protected artifacts remain unchanged.
2. Compare relevant hashes.
3. Record any discrepancies.
4. Distinguish changes made by external processes from changes made by Lab when possible.
5. Do not claim successful preservation if it cannot be established.

Use a bounded and documented hashing strategy for large datasets.

---

# PART IV — TECHNICAL ARCHITECTURE

## 8. Recommended technology stack

Use the following architecture as the preferred implementation approach.

### Frontend

- React.
- TypeScript.
- Vite.
- Tailwind CSS or an equivalent maintainable styling system.
- BlockNote for block-based document editing.
- Plotly for scientific visualization.
- KaTeX for mathematical expressions.
- xterm.js or an equivalent safe read-only terminal log viewer.
- Lucide icons or an equivalent consistent icon system.

### Backend

- Python.
- FastAPI.
- Pydantic for typed validation.
- SQLite for persistent application data.
- REST API.
- WebSocket for live event delivery.
- Background services with controlled resource usage.

### Local monitoring

- psutil.
- NVIDIA NVML through a compatible supported Python binding.
- Watchdog or an equivalent reliable file monitoring mechanism.
- Standard Windows process inspection capabilities.

### Testing

- Pytest.
- Frontend component tests where appropriate.
- Playwright for end-to-end browser tests.
- Integration tests for agent synchronization.
- Scientific data consistency tests.

### Development principles

- Modular architecture.
- Clear separation of concerns.
- Typed interfaces.
- Explicit data contracts.
- Reusable components.
- No unnecessary microservices.
- No unnecessary external infrastructure.
- No cloud dependency for core features.
- No GPU requirement for running Lab itself.

Inspect available Python, Node.js, npm, Windows capabilities, and package compatibility before selecting exact versions.

Pin dependencies and generate appropriate lockfiles.

If a recommended library is incompatible or unsuitable, select a justified alternative that preserves the agreed product behavior.

Do not abandon important features merely because the first library selection fails.

Document all material architecture decisions.

---

## 9. Deployment model

Lab is a local application.

The backend must bind only to loopback addresses, preferably:

`127.0.0.1`

Do not bind to `0.0.0.0`.

Do not configure public hosting.

Do not configure network tunneling.

Do not require an external user account.

Do not require internet access for core functionality after installation.

Prefer serving the production frontend and backend through a single local origin.

The development environment may use separate local frontend and backend ports when necessary, provided their configuration remains secure.

### Windows launcher

Provide:

`Launch Lab.bat`

The launcher should:

1. Locate the Lab installation directory.
2. Validate required local files.
3. Activate or use the Lab-specific environment.
4. Start the necessary local application services.
5. Detect whether Lab is already running.
6. Handle occupied ports appropriately.
7. Check backend readiness.
8. Open the correct local browser address.
9. Provide understandable errors when startup fails.

The normal launcher should not reinstall dependencies every time it runs.

Provide separate documented setup and maintenance commands.

If a shutdown utility is provided, it must stop only Lab-owned application services.

It must never stop independent research processes.

---

## 10. Recommended directory structure

Organize the application approximately as follows:

```text
F:\SkripsiIndo\Lab\
│
├── frontend\
│   ├── src\
│   │   ├── app\
│   │   ├── components\
│   │   ├── features\
│   │   ├── pages\
│   │   ├── hooks\
│   │   ├── services\
│   │   ├── stores\
│   │   ├── types\
│   │   └── styles\
│   ├── public\
│   ├── tests\
│   └── package.json
│
├── backend\
│   ├── app\
│   │   ├── api\
│   │   ├── core\
│   │   ├── database\
│   │   ├── models\
│   │   ├── schemas\
│   │   ├── services\
│   │   ├── repositories\
│   │   ├── monitoring\
│   │   ├── artifacts\
│   │   ├── synchronization\
│   │   └── security\
│   ├── migrations\
│   └── tests\
│
├── bridge\
│   ├── sdk\
│   ├── cli\
│   ├── schemas\
│   ├── examples\
│   └── integrations\
│
├── workspace\
│   ├── database\
│   └── attachments\
│
├── runtime\
│   ├── events\
│   ├── outbox\
│   ├── logs\
│   ├── telemetry\
│   └── cache\
│
├── snapshots\
├── exports\
├── backups\
├── config\
├── scripts\
├── tests\
├── docs\
├── AGENTS.md
├── LAB_INTEGRATION.md
├── README.md
├── Setup Lab.bat
└── Launch Lab.bat
```

You may refine this structure when technically justified.

Keep application-owned mutable files clearly separated from scientific source artifacts.

---

# PART V — DESIGN AND USER EXPERIENCE

## 11. Overall visual direction

The application must use a minimalist professional design inspired by Notion.

Do not create a generic administration dashboard.

Do not use an excessive number of colored cards.

Do not make the application look like a futuristic gaming interface.

Do not use excessive gradients, glowing effects, unnecessary illustrations, or decorative animations.

The interface should feel like a calm scientific workspace.

### Design characteristics

- White or near-white main canvas.
- Warm neutral sidebar.
- Subtle borders.
- Restrained blue accent.
- Consistent typography.
- Spacious layouts.
- Clear visual hierarchy.
- Minimal decoration.
- Simple icons.
- Accessible contrast.
- Consistent interactive states.
- Readable scientific charts.
- Professional tables.
- Responsive content layouts.

### Suggested palette

- Canvas: `#FFFFFF`.
- Sidebar: `#F7F7F5`.
- Primary text: `#37352F`.
- Secondary text: `#787774`.
- Accent: `#337EA9`.
- Borders: `#E5E5E2`.
- Success: muted green.
- Warning: muted amber.
- Error: muted red.

Use semantic colors consistently.

Do not communicate scientific categories or status through color alone.

The primary appearance must be light mode.

A dark terminal component is acceptable.

### Typography

Use a clean professional sans-serif font with good readability.

Prefer bundled local fonts or reliable system fonts.

Do not require external font services during normal offline operation.

Mathematics, code, tables, and scientific symbols must render correctly.

### Navigation

The sidebar should be collapsible and organized into logical groups.

Provide:

- Global search.
- Breadcrumbs.
- Clear active-page indication.
- Nested navigation.
- Recent pages.
- Keyboard-friendly interactions.
- Consistent page headers.
- Appropriate empty states.
- Loading states.
- Recoverable error states.

Prioritize desktop and laptop use.

Presentation mode must work comfortably on a projector and widescreen monitor.

---

## 12. Main application navigation

Use the following information architecture.

### Workspace

- Overview.
- Research Journey.
- Research Pages.

### Laboratory

- Live Lab.
- Agent Sessions.
- Terminal Logs.
- System Resources.

### Scientific Research

- Dataset.
- Theory.
- Methodology.
- Literature.
- Experiments.
- Results.
- Image Inspector.
- Scientific Review.

### Academic

- Presentation Studio.
- Supervisor Meetings.
- Documents and Archives.

### Settings

- Application settings.
- Artifact registry.
- Integration settings.
- Connection status.
- Backup and maintenance information.

Related functions may be organized into tabs rather than excessive independent pages.

Do not implement project creation or project switching.

---

# PART VI — WORKSPACE MODULES

## 13. Research Overview

The Overview page must provide an immediate understanding of the entire research project.

Include:

- Current research title or working title.
- Current research question.
- Research stage.
- Current focus.
- Dataset summary.
- Baseline results.
- Important stress-test findings.
- Independent review summary.
- Outstanding methodological limitations.
- Recent research activity.
- Upcoming meeting agenda when one is recorded.
- Recently updated research pages.
- Current laboratory connection status.

Do not invent meeting dates or supervisor approvals.

Avoid fabricated research completion percentages.

Distinguish:

- Completed execution.
- Verified results.
- Supported scientific interpretation.
- Pending review.
- Unresolved questions.
- Human-approved decisions.
- Unauthorized future work.

A completed experiment is not automatically a validated scientific conclusion.

---

## 14. Research Journey

Create a complete historical timeline of the thesis.

Include all available documented stages:

1. Initial acoustic anomaly detection research.
2. MIMII DUE investigations.
3. Fourier Transform and spectral feature exploration.
4. Supervisor feedback.
5. Transition to computer vision.
6. MVTec AD 2 preliminary research.
7. Preliminary preprocessing and aspect ratio experiments.
8. Casting Product dataset selection.
9. Dataset preparation.
10. EXP001.
11. AUDIT002.
12. EXP002.
13. EXP003.
14. Independent Scientific Review.
15. Current research status.

For each milestone, provide:

- Title.
- Date or approximate period, when supported.
- Research objective.
- Scientific question.
- Work performed.
- Methods investigated.
- Important results.
- Problems encountered.
- Decisions made.
- Reasons for decisions.
- Supporting evidence.
- Related documents.
- Related experiments.
- Remaining limitations.

Do not invent dates or events.

If only the ordering of historical events is established, preserve their ordering without inventing exact timestamps.

Clearly identify reconstructed historical records.

Historical reconstruction is not equivalent to recorded live telemetry.

---

## 15. Editable Research Pages

Implement a genuinely functional Notion-inspired block-based editor.

The researcher and authorized agents must be able to:

- Create pages.
- Rename pages.
- Organize pages into a hierarchy.
- Edit page content.
- Duplicate pages.
- Archive pages.
- Restore archived pages.
- Reorder pages and blocks.
- Search page contents.
- View revision history.
- Restore earlier versions as new revisions.

### Standard blocks

Support:

- Paragraph.
- Heading.
- Bulleted list.
- Numbered list.
- Checklist.
- Quote.
- Callout.
- Divider.
- Toggle or collapsible section.
- Image.
- Gallery.
- Table.
- Code.
- Mathematical equation.
- Link.
- File attachment.
- Page reference.

### Scientific blocks

Implement reusable connected research blocks.

Include:

- Metric card.
- Experiment chart.
- Dataset gallery.
- Image comparison.
- Anomaly heatmap.
- Confusion matrix.
- Research claim.
- Reviewer finding.
- Literature reference.
- Artifact reference.
- Live research progress.
- System telemetry summary.

A scientific block must reference validated source data rather than contain manually duplicated experimental values.

For example, an AUROC block should store an experiment and metric reference, not an independently editable numerical value.

Users may edit the block title, surrounding interpretation, visualization options, and display settings.

The underlying scientific evidence remains protected.

### Editing experience

Provide:

- Slash command menu.
- Drag-and-drop reordering.
- Autosave.
- Undo and redo.
- Save status indication.
- Keyboard shortcuts.
- Validation errors.
- Conflict detection.
- Revision history.

Do not store only rendered HTML if that prevents reliable editing and restoration.

Use a versioned structured document representation.

---

## 16. Global search

Implement search across:

- Research pages.
- Experimental records.
- Scientific claims.
- Reviewer findings.
- Literature.
- Meeting records.
- Presentation titles.
- Registered documents.
- Dataset image identifiers.
- Research session metadata.

Use local indexing or SQLite full-text search where appropriate.

Search must not indiscriminately index the user's personal files.

Show result categories and contextual information.

Selecting a result should open the actual associated content.

---

# PART VII — SCIENTIFIC RESEARCH MODULES

## 17. Dataset Explorer

This must be a functional scientific dataset exploration interface.

Read actual images and metadata from the approved research repository.

Do not use internet-sourced images as replacements.

### Dataset summary

Display:

- Dataset source.
- Dataset version, when known.
- Dataset license.
- Collection names.
- Included and excluded collections.
- Image counts.
- Class counts.
- Image dimensions.
- Image format.
- Channel characteristics.
- Split composition.
- Integrity verification results.
- Known limitations.

### Gallery

Provide:

- Thumbnail grid.
- Pagination or virtualization.
- Lazy loading.
- Image preview.
- Filename and image ID search.
- Class filter.
- Collection filter.
- Split filter.
- Brightness and contrast filters when corresponding statistics exist.
- Prediction outcome filter when predictions are available.
- Sorting.
- Multi-image comparison.

Do not load all images into browser memory simultaneously.

### Image detail

Display available information such as:

- Image identifier.
- Source path.
- Ground-truth label.
- Dataset split.
- Image dimensions.
- File format.
- Available hashes.
- Photometric statistics.
- Experiment predictions.
- Anomaly scores.
- Related transformed conditions.
- Available anomaly maps.
- Related near-duplicate candidates.

### Dataset integrity

Provide views for:

- Exact duplicate investigation.
- Near-duplicate candidate pairs.
- Strong similarity candidates.
- Candidate graph groups.
- Cross-split candidates.
- Cross-label candidates.
- Sensitivity analysis.
- Unresolved physical-component identity.

Use precise scientific terminology.

Near-duplicate candidates must not automatically be presented as confirmed identical physical components.

No exact duplicates must not be translated into a claim of zero leakage.

---

## 18. Theory and Concepts

Populate an editable scientific knowledge base using existing documentation and reviewed evidence.

All newly authored explanations must be in English.

Each concept should support three levels of explanation.

### Level 1 — Conceptual explanation

An understandable explanation suitable for a student or supervisor unfamiliar with the implementation.

### Level 2 — Mathematical explanation

Relevant equations, variable definitions, and interpretation.

### Level 3 — Actual implementation

How the concept is implemented in the research source code, including references to relevant files and functions.

Important topics include:

- Industrial anomaly detection.
- Normal-only learning.
- Unsupervised and one-class anomaly detection terminology.
- Convolutional neural networks.
- Pretrained backbones.
- Feature extraction.
- Receptive fields.
- Multi-scale feature construction.
- Interpolation.
- Spatial pooling.
- Memory banks.
- Coreset selection.
- Euclidean distance.
- Nearest-neighbor search.
- Image anomaly score.
- Anomaly heatmaps.
- Threshold calibration.
- ROC curves and AUROC.
- Precision-recall curves and Average Precision.
- Confusion matrices.
- FPR and FNR.
- Balanced accuracy.
- Class imbalance.
- Distribution shift.
- Synthetic photometric transformations.
- Brightness.
- Gamma.
- Contrast.
- Clipping.
- Paired experimental design.
- Bootstrap confidence intervals.
- Wilcoxon signed-rank tests.
- McNemar tests.
- Multiple comparison correction.

Do not populate theory pages with inaccurate generic descriptions.

Distinguish the original algorithm, official implementation, and actual local implementation.

---

## 19. Methodology

Create an interactive and evidence-linked explanation of the actual research methodology.

Include:

- Dataset acquisition.
- Dataset selection.
- Integrity checks.
- Data splitting.
- Normal-only fitting protocol.
- Input preprocessing.
- Frozen feature extraction.
- Actual feature construction.
- Coreset selection.
- Memory bank construction.
- Nearest-neighbor scoring.
- Image score calculation.
- Threshold calibration.
- Image classification.
- Heatmap generation.
- Experimental evaluation.
- Statistical analysis.

Provide readable pipeline diagrams.

Where possible, link each stage to:

- Source code.
- Configuration files.
- Actual tensor dimensions.
- Input and output artifacts.
- Relevant theoretical explanations.
- Reviewer findings.
- Known limitations.

Include a dedicated comparison between:

1. Original PatchCore paper.
2. Official PatchCore repository.
3. Local Simplified PatchCore implementation.

Do not claim equivalence where the independent review established material differences.

Source code should be viewable and searchable but not editable through Lab.

---

## 20. Literature Review

Build a structured literature registry.

Each literature record should support:

- Title.
- Authors.
- Publication year.
- Venue.
- DOI.
- Original URL.
- Research objective.
- Dataset.
- Method.
- Training protocol.
- Evaluation protocol.
- Reported results.
- Limitations.
- Relevance to the thesis.
- Review status.
- Associated research claims.
- Local reference files when available.

Provide:

- Literature comparison table.
- Search.
- Filters.
- Paper detail pages.
- Research gap discussion.
- Literature-to-claim links.
- Code repository references.

Prioritize the existing research literature registry and independent reviewer literature investigation.

Retain references to relevant work concerning:

- Original PatchCore.
- Casting Product anomaly detection.
- Farady and colleagues' work.
- Lim and colleagues' work.
- Generative casting anomaly detection.
- MVTec AD 2.
- MVTec-C.
- Transformation-response anomaly detection research.
- Relevant public code repositories.

Verify bibliographic information against available sources.

Do not invent authors, dates, titles, methods, results, or DOIs.

Do not claim novelty merely because an identical experiment was not found.

Do not automatically download copyrighted papers or other restricted material.

---

## 21. Experiment Tracker

Implement a persistent experiment registry.

Each experiment record must contain:

- Stable experiment ID.
- Title.
- Description.
- Research objective.
- Research question.
- Hypotheses, if documented.
- Execution date, if available.
- Agent attribution.
- Configuration.
- Dataset and split references.
- Model references.
- Evaluation protocol.
- Metric references.
- Generated artifacts.
- Execution logs.
- Scientific interpretation.
- Verification status.
- Reviewer findings.
- Limitations.
- Related research decisions.

Import the existing experiments and audits:

- EXP001.
- AUDIT002.
- EXP002.
- EXP003.
- Independent Scientific Review.

Preserve original experiment names and directory names.

For example, a directory beginning with `004_` must not automatically be interpreted as EXP004 if the actual documentation identifies it as EXP003.

Create explicit mappings between canonical experiment IDs and physical directories.

### Experiment lifecycle

Support distinct states such as:

- Proposed.
- Awaiting approval.
- Authorized.
- Running.
- Interrupted.
- Failed.
- Execution completed.
- Awaiting verification.
- Verified with limitations.
- Reviewed.
- Archived.

Do not automatically infer scientific verification from a successful exit code.

Do not create a new active experiment merely by observing a new file.

Future scientific work must be explicitly authorized by the researcher.

---

## 22. Results Explorer

Build a complete interactive scientific results interface.

Use actual CSV, JSON, and other validated research artifacts.

### Baseline visualizations

Include:

- Image-level AUROC.
- Average Precision.
- Accuracy.
- Balanced accuracy.
- Precision.
- Recall.
- Specificity.
- FPR.
- FNR.
- F1-score.
- Confusion matrix.
- ROC curve.
- Precision-recall curve.
- Anomaly score distribution.
- Validation threshold distribution.

### Photometric investigation

Include available:

- Brightness distributions.
- Contrast distributions.
- Class-wise descriptive statistics.
- Effect sizes.
- Correlations.
- Diagnostic baseline comparisons.
- Statistical significance results.
- Appropriate confidence intervals.

Clearly distinguish intensity-selected pixel subsets from validated physical foreground masks.

### Photometric stress tests

Include:

- Brightness condition explorer.
- Gamma condition explorer.
- Contrast condition explorer.
- AUROC versus transformation parameter.
- FPR versus transformation parameter.
- FNR versus transformation parameter.
- Balanced accuracy versus transformation parameter.
- Reference-condition comparison.
- Confusion matrices.
- Score distribution changes.
- Prediction transitions.
- Paired score changes.
- Confidence intervals.
- Available clipping statistics.
- Individual image vulnerability.

Support appropriate interactions:

- Condition selection.
- Metric selection.
- Chart zoom.
- Hover details.
- Legend toggling.
- Class filters.
- Baseline comparison.
- Image-level drill-down.
- Figure export.

### Scientific visualization requirements

- Use correctly scaled axes.
- Show units.
- Clearly identify percentage values versus proportions.
- Distinguish percentage changes from percentage-point changes.
- Use numerical spacing for numerical transformation parameters where appropriate.
- Clearly label the reference condition.
- Do not compare severity across transformation families as though their severities were matched.
- Display confidence interval assumptions.
- Show denominator counts.
- Do not present partial metrics as final metrics.
- Explain unavailable metrics.
- Never fabricate missing values.

Provide accessible tables as alternatives to graphical displays.

---

## 23. Image Inspector

The Image Inspector must support detailed investigation of individual images.

For a selected image, show available:

- Original image.
- Model input image.
- Transformed image.
- Raw patch anomaly map.
- Smoothed anomaly map.
- Heatmap overlay.
- Ground-truth label.
- Original anomaly score.
- Transformed anomaly score.
- Score difference.
- Fixed threshold.
- Predicted label.
- Prediction transition.
- Photometric statistics.
- Clipping information.
- Related experimental condition.
- Related reviewer evidence.

Provide synchronized side-by-side comparison.

Support appropriate image zoom and inspection.

Use consistent heatmap color scales when comparing images or conditions.

If the historical evidence uses different scales, clearly disclose that limitation.

Do not generate a fake heatmap when a corresponding map is unavailable.

Do not display a heatmap from one image alongside the score of another image.

Do not imply pixel-level localization accuracy without valid ground-truth masks.

### No live inference requirement

Lab must not run the scientific model to generate new predictions or fill missing historical results.

Use precomputed research artifacts.

Deterministic image rendering may be performed for visualization when the exact transformation is known and approved for local use, but it must be labeled as reconstructed visualization rather than newly measured model output.

Do not run model inference as an implementation side effect.

---

## 24. Independent Scientific Review

This module must faithfully represent the latest independent reviewer outputs.

Import available:

- Main scientific review.
- Technical review.
- Methodological review.
- Scientific insights.
- Literature and research gap review.
- Claim verification matrix.
- Findings register.
- Thesis readiness assessment.
- Defense questions and answers.
- Evidence manifest.
- Review execution logs.
- Supporting tables and figures.

### Findings interface

Allow filtering by:

- Severity.
- Status.
- Affected experiment.
- Finding category.
- Scientific consequence.
- Confidence.
- Required correction.
- Resolution status.

### Claim verification interface

Display:

- Original claim.
- Evidence.
- Reviewer judgment.
- Corrected wording.
- Source references.
- Scientific limitations.
- Human approval status, when applicable.

### Scientific insights

Provide structured pages describing:

- Observation.
- Supporting analysis.
- Interpretation.
- Alternative explanations.
- Confidence.
- Limitations.
- Relevance to the thesis.

Do not confuse scientific findings with software bugs.

Do not describe all major findings as confirmed implementation errors.

### Reviewer integrity

Preserve independent reviewer statements as source evidence.

The researcher may create editable responses, discussion pages, corrections, and resolution notes.

The original reviewer verdict must remain unchanged.

---

# PART VIII — LIVE LABORATORY

## 25. Operational concept

Lab must monitor actual local research activities.

The researcher normally instructs Antigravity to conduct scientific research through coding tasks, scripts, command execution, file operations, and local analysis.

Lab must provide a meaningful interface for observing those activities.

However, Lab is a monitoring application.

It must not become a remote command execution platform or experiment controller.

### Explicitly prohibited capabilities

Do not implement:

- Execute-command buttons.
- Interactive shells exposed through the website.
- Arbitrary Python execution endpoints.
- Model training controls.
- Experiment start controls.
- Process kill buttons.
- Agent control buttons.
- Automatic scientific experiment scheduling.
- Automatic authorization of future experiments.

The read-only terminal viewer must not accept command input.

External agents remain responsible for executing research commands under the researcher's existing instructions.

---

## 26. Monitoring capability levels

Implement and clearly distinguish three monitoring levels.

### Level 1 — Automatic local monitoring

Available without changing scientific scripts, within technical limits.

Monitor:

- CPU utilization.
- RAM usage.
- Storage usage.
- Available NVIDIA GPU telemetry.
- Relevant research process information.
- Approved research directory changes.

### Level 2 — Connected execution monitoring

Available when an agent or researcher uses the Lab Bridge execution wrapper.

Monitor:

- Command identity.
- Session identifier.
- Process ID.
- Process creation time.
- Parent-child relationships when available.
- Working directory.
- Start time.
- stdout.
- stderr.
- Execution duration.
- Exit code.
- Process completion or failure.

### Level 3 — Scientific telemetry

Available when the research agent or script explicitly reports structured scientific events.

Monitor:

- Experiment stages.
- Processed sample counts.
- Total sample counts.
- Batch progress.
- Condition progress.
- Feature extraction progress.
- Memory bank construction progress.
- Available intermediate anomaly scores.
- Available provisional metrics.
- Generated figures.
- Generated heatmaps.
- Research documentation progress.

Do not infer Level 2 or Level 3 information from general operating system activity alone.

Do not claim that arbitrary existing terminal output can be captured automatically.

---

## 27. Live Lab page

Create a clear real-time laboratory overview.

Display:

- Backend connection state.
- Bridge connection state.
- Active registered research sessions.
- Last event received.
- Current task stage, if reported.
- Actual progress, if reported.
- Active connected processes.
- Resource utilization.
- Recent logs.
- Recent errors and warnings.
- Newly generated artifacts.
- Scientific telemetry.
- Recent agent activity.

Use timestamps and freshness indicators.

Clearly display:

- Live.
- Idle.
- Running.
- Completed.
- Failed.
- Interrupted.
- Stale.
- Disconnected.
- Unknown.
- Unavailable.

Do not display fabricated progress percentages.

If total work is unknown, show an indeterminate progress state rather than inventing a denominator.

An agent heartbeat must not be interpreted as proof that a particular scientific computation is progressing.

---

## 28. System Resources

Monitor the actual local system.

### CPU

- Overall utilization.
- Available logical CPU information.
- Relevant research process CPU utilization.

### RAM

- Total memory.
- Used memory.
- Available memory.
- Relevant research process memory usage.

### GPU

When supported:

- GPU name.
- GPU utilization.
- VRAM used.
- VRAM available.
- Temperature.
- Other reliable available telemetry.

If NVML is unavailable or a measurement is unsupported, report that explicitly.

Do not substitute simulated values.

System-wide GPU utilization must not be attributed to a specific research session unless supported by reliable process-level information.

### Storage

Monitor:

- Available space on relevant research and application drives.
- Lab database size.
- Runtime log storage.
- Snapshot storage.
- Research artifact storage summaries where practical.

Avoid repeated expensive directory scans.

### Suggested update intervals

- CPU, RAM, and GPU: approximately every 1–2 seconds.
- Process discovery: approximately every 2–5 seconds.
- File updates: event-driven with debouncing.
- Logs: as received.
- Scientific events: as received.

Treat these as engineering targets, not guaranteed timing.

Measure monitoring overhead on the actual machine.

Lab must not significantly interfere with research execution.

---

## 29. Research process monitoring

Create a process monitoring service.

For explicitly connected research processes, record:

- Stable process record ID.
- PID.
- Process creation time.
- Research session.
- Registered agent.
- Process name.
- Working directory, when available.
- Sanitized command information.
- Start time.
- Runtime.
- Status.
- Exit code when observed.

Use PID plus creation time or an equivalent identity mechanism to avoid PID reuse errors.

Distinguish:

- Explicitly registered process.
- Automatically detected candidate research process.
- Confirmed research process.
- Unrelated process.

Do not indiscriminately expose command lines of unrelated processes.

Automatic process detection must be restricted to approved research scope and documented matching rules.

When process exit information is not observed, use an appropriate unknown or interrupted status.

Do not invent exit codes.

---

## 30. Terminal Logs

Provide a real read-only terminal log viewer.

For connected commands, support:

- stdout streaming.
- stderr streaming.
- Timestamp display.
- Session selection.
- Process selection.
- Search.
- Severity filtering.
- Auto-scroll toggle.
- Pause visual scrolling without pausing collection.
- Copy selected logs.
- Log export.
- Historical logs.

Support Windows command execution environments, including CMD and PowerShell, through an appropriate local bridge mechanism.

Handle carriage returns and common progress output when practical.

Prevent terminal output from being interpreted as executable HTML or JavaScript.

Do not expose an interactive terminal shell.

Do not claim complete terminal capture for commands that were not connected to the bridge.

---

## 31. Agent Sessions

Implement a persistent research session system.

A session represents a research task performed by an identified contributor.

Examples include:

- Dataset analysis.
- Experiment execution.
- Literature investigation.
- Scientific review.
- Documentation.
- Software implementation.
- Technical verification.

Each session should contain:

- Session ID.
- Agent identity.
- Task title.
- Task description.
- Research objective.
- Related experiment.
- Sanitized prompt or task reference, when explicitly supplied.
- Start timestamp.
- End timestamp.
- Heartbeats.
- Reported task stages.
- Registered processes.
- Logs.
- Generated artifacts.
- Errors.
- Warnings.
- Workspace contributions.
- Completion status.

Allow multiple sessions when appropriate.

Do not treat the agent's private internal reasoning or inaccessible internal application state as available session information.

Only record information actually reported, collected, or explicitly imported.

### Session replay

Provide historical session visualization using recorded events.

Allow the researcher to inspect:

- Event order.
- Timeline.
- Process history.
- Log output.
- Metric history.
- Artifact creation.
- Workspace updates.
- Final status.

Clearly distinguish reconstructed historical research from sessions actually captured by Lab.

Do not create synthetic session logs for earlier experiments.

---

## 32. Live scientific visualization

Implement a framework for updating scientific visualizations as valid data arrives.

Examples:

- Samples processed over time.
- Current experimental condition.
- Feature extraction progress.
- Anomaly score distribution.
- Intermediate evaluation metrics.
- Memory bank construction progress.
- Newly created figures and maps.

A visualization must be linked to actual structured events or validated artifact data.

Do not generate random values to keep graphs visually active.

Partial evaluation results must be labeled **Provisional**.

Display the number of processed samples and relevant class counts.

Do not compute or display an AUROC value from a single-class subset as though it were valid.

Do not declare a scientific result verified merely because a metric event was received.

---

# PART IX — HYBRID AGENT INTEGRATION

## 33. Integration philosophy

Build an integration protocol that does not depend on undocumented Antigravity internals.

The same integration should be usable by:

- Antigravity.
- Codex.
- Other compatible local coding agents.
- Human researchers.
- Authorized research scripts.

The preferred architecture consists of:

1. Local Lab Bridge SDK.
2. Local Lab Bridge CLI.
3. Durable event storage.
4. Local ingestion API.
5. Synchronization service.
6. Persistent database.
7. WebSocket event delivery.
8. Research workspace editing API.

Use the following principle:

**Persist first, synchronize second.**

An agent should be able to report research activity even while the Lab backend is unavailable.

---

## 34. Durable event architecture

Design a reliable local event outbox.

Requirements:

- Unique event identifiers.
- Explicit schema versions.
- Persistent events.
- Per-session or per-producer ordering.
- Timestamp recording.
- Synchronization acknowledgments.
- Retry behavior.
- Idempotent ingestion.
- Duplicate prevention.
- Invalid-event quarantine.
- Recovery after application restart.
- Safe handling of partially written data.
- Bounded storage growth.

Choose a safe implementation, such as atomic per-event spool files or carefully designed producer-specific append-only event streams.

Avoid unsafe concurrent writes to an unprotected shared JSON file.

If an event is delivered successfully but the acknowledgment is lost, replaying the event must not duplicate its effects.

Do not remove unacknowledged events prematurely.

### Expected synchronization behavior

| Scenario | Required behavior |
|---|---|
| Lab open | Live updates |
| Browser closed | Connected collection continues if required services or producers remain active |
| Backend stopped | Connected producers persist events locally |
| Backend restarted | Pending events synchronize |
| Duplicate event | Safe deduplication |
| Invalid event | Reject and report |
| Producer interrupted | Preserve already-persisted events |
| Out-of-order arrival | Preserve sequence information and reconcile appropriately |
| Missing heartbeat | Report stale or disconnected |
| Partial artifact write | Wait until safely readable or explicitly finalized |

The system must not pretend that events are being recorded when neither an active collector nor an integrated producer is available.

---

## 35. Standard event schema

Use typed and versioned event contracts.

The following is an illustrative event:

```json
{
  "schema_version": "1.0",
  "event_id": "unique-event-id",
  "session_id": "research-session-id",
  "producer_id": "producer-identifier",
  "sequence": 12,
  "occurred_at": "2026-12-01T12:30:00+08:00",
  "agent": "antigravity",
  "event_type": "experiment.progress",
  "payload": {
    "experiment_id": "EXAMPLE",
    "stage": "inference",
    "processed": 540,
    "total": 870,
    "unit": "images"
  }
}
```

The example is a schema illustration only.

Do not register it as a real research event.

Support event types covering at least:

- `session.started`
- `session.heartbeat`
- `session.completed`
- `session.failed`
- `session.interrupted`
- `task.created`
- `task.updated`
- `process.started`
- `process.exited`
- `log.received`
- `experiment.progress`
- `metric.recorded`
- `artifact.created`
- `artifact.verified`
- `page.created`
- `page.updated`
- `finding.created`
- `claim.proposed`
- `decision.proposed`
- `error.reported`
- `warning.reported`

Define specific payload schemas for each event type.

Do not use unrestricted arbitrary payloads for every operation.

Validate numerical fields, identifiers, timestamps, paths, sizes, and allowed values.

Distinguish event occurrence time from ingestion time.

---

## 36. Lab Bridge SDK

Provide a documented Python SDK suitable for local research workflows.

Design an intuitive interface capable of operations such as:

```python
from lab_bridge import LabSession

with LabSession(
    agent="antigravity",
    title="Research task",
    experiment_id=None
) as session:
    session.log("Research task initialized")
    session.progress(
        stage="verification",
        processed=10,
        total=100
    )
    session.record_metric(
        name="example_metric",
        value=0.95,
        status="provisional"
    )
```

This is an illustrative interface design.

You may improve the API structure.

The SDK must:

- Persist events locally.
- Attempt synchronization when available.
- Handle backend unavailability.
- Report errors without silently losing events.
- Support structured session management.
- Support progress updates.
- Support metric reporting.
- Support artifact registration.
- Support graceful completion and failure reporting.

Use non-scientific test fixtures to demonstrate these capabilities.

Do not alter existing experimental scripts during this implementation.

Future research scripts may adopt the SDK when separately authorized.

---

## 37. Lab Bridge CLI

Provide a command-line interface usable by Antigravity and Codex.

Support operations conceptually equivalent to:

```text
lab session start
lab session heartbeat
lab session finish
lab session fail

lab event emit
lab progress report
lab metric record
lab artifact register

lab page create
lab page update

lab finding create
lab decision propose

lab sync status
lab sync retry
lab doctor
```

The exact command syntax may be refined.

Provide an external monitored execution wrapper conceptually equivalent to:

```text
lab monitor --session SESSION_ID -- python authorized_script.py
```

The wrapper may execute a command when explicitly invoked from an external terminal by the researcher or agent.

It must not be callable through a browser command-execution API.

The wrapper should capture process metadata, stdout, stderr, duration, and observed exit status while preserving the underlying process behavior as much as practical.

Do not use the wrapper to run unauthorized scientific experiments.

Provide clear Windows CMD and PowerShell examples.

Ensure the bridge works without activating the original research environment for its own dependencies.

---

## 38. Antigravity integration

Investigate the available local Antigravity execution workflow.

Do not assume a private API exists.

Do not scrape undocumented internal agent storage, private transcripts, credentials, or unrelated IDE state.

Provide a reliable integration path through:

- Lab Bridge CLI.
- Lab Bridge SDK.
- Explicit agent events.
- Connected command execution.
- Approved artifact monitoring.
- Workspace API contributions.

Create a reusable agent instruction template explaining how Antigravity should interact with Lab during future research tasks.

The template must instruct the agent to:

1. Register a session.
2. Identify the authorized task.
3. Report real progress.
4. Connect relevant command output.
5. Register created artifacts.
6. Report provisional and final result status accurately.
7. Document failures.
8. Update editable research pages when appropriate.
9. Propose scientific decisions instead of approving them.
10. End the session accurately.

Demonstrate the integration using a real, harmless local task.

The demonstration must not be EXP004 or a model inference run.

Acceptable demonstrations include:

- Reading an authorized sample metadata file.
- Running a small synthetic progress-reporting script.
- Creating a test artifact inside Lab.
- Demonstrating a connected terminal process.
- Demonstrating offline event persistence and recovery.

Clearly label demonstration sessions as integration tests.

Do not insert them into the actual scientific experiment history.

If actual Antigravity-specific integration cannot be demonstrated in the available environment, explicitly report that limitation.

A generic bridge demonstration must not be misrepresented as a verified direct Antigravity integration.

---

## 39. Codex integration

Provide equivalent documentation for Codex as an independent reviewer and development agent.

Codex should be able to:

- Register a review session.
- Report progress.
- Register review artifacts.
- Create editable discussion pages.
- Register findings.
- Propose corrections.
- Link evidence.
- Propose research decisions.

Codex must not be able to silently replace original scientific evidence or approve academic decisions on behalf of the researcher.

Do not require special proprietary Codex APIs for the basic integration.

---

## 40. Local API design

Provide typed API contracts for:

- Application status.
- Sessions.
- Events.
- Processes.
- Logs.
- Telemetry.
- Artifacts.
- Dataset records.
- Experiment records.
- Metrics.
- Research pages.
- Page revisions.
- Claims.
- Findings.
- Decisions.
- Meetings.
- Presentations.
- Snapshots.
- Search.
- Settings.

Use an appropriate local authentication or integration-token mechanism for agent operations.

Do not expose unrestricted filesystem operations.

Do not expose arbitrary command execution.

Protect the human approval boundary.

Provide appropriate API validation and error responses.

Generate API documentation and integration examples.

---

# PART X — DATA ARCHITECTURE

## 41. Source of truth

Maintain explicit authoritative sources for different information.

| Data category | Source of truth |
|---|---|
| Raw images | Existing research dataset |
| Dataset splits | Existing split manifests |
| Historical predictions | Existing prediction artifacts |
| Original metrics | Existing experimental artifacts |
| Reviewed metrics | Validated reviewer artifacts |
| Original reports | Protected source documents |
| Editable research pages | Lab database |
| Research decisions | Human-approved decision register |
| Agent activities | Recorded structured events |
| Connected logs | Captured stdout and stderr |
| Meeting records | Lab workspace |
| Presentations | Versioned presentation documents |
| Historical presentations | Frozen snapshots |

Do not create multiple conflicting editable copies of scientific metrics.

If an original result and a corrected reviewed result differ, preserve both with source attribution and a discrepancy explanation.

---

## 42. Artifact Registry

Implement a central artifact registry.

Each artifact record should contain appropriate fields including:

- Stable artifact ID.
- Logical artifact type.
- Research phase.
- Related experiment.
- Approved root identifier.
- Validated relative path.
- File format.
- File size.
- Modification timestamp.
- Content hash where required.
- Source status.
- Verification status.
- Schema information.
- Related records.
- Import warnings.

Use explicit adapters for known research artifact formats.

Do not assume all CSV files have identical columns.

Do not interpret arbitrary JSON files as scientific experiment results.

### Artifact states

Support:

- Discovered.
- Pending validation.
- Valid.
- Invalid.
- Missing.
- Changed.
- Superseded.
- Verified.
- Unavailable.

### Safe file synchronization

Handle:

- Partial writes.
- Atomic file replacement.
- Duplicate notifications.
- File deletion.
- File renaming.
- Temporary files.
- Invalid schemas.
- Stale caches.
- File permission errors.

Use file watchers with debouncing and a periodic reconciliation mechanism.

Do not display incomplete CSV or JSON files as final scientific results.

---

## 43. Database design

Use SQLite or a justified equivalent local database.

Create versioned migrations.

Design persistent entities for:

- Pages.
- Page blocks or structured document bodies.
- Page revisions.
- Sessions.
- Events.
- Processes.
- Log records or log references.
- Telemetry history.
- Artifacts.
- Experiments.
- Claims.
- Findings.
- Decisions.
- Meetings.
- Presentations.
- Slides.
- Snapshots.
- Integration identities.
- Application settings.
- Import records.
- Activity feed.

Use stable IDs, appropriate indexes, constraints, and foreign keys.

Use database transactions for multi-step updates.

Prevent duplicate ingestion.

Handle concurrent access safely.

Keep large binary scientific artifacts outside the database unless a specific use case justifies storing them.

Use bounded storage and retention for high-frequency telemetry.

Document retention policies.

Do not delete scientific event history merely to reduce database size.

Provide explicit backup and archive procedures.

---

## 44. Workspace revision and conflict management

Every editable page and presentation must support revision tracking.

Record:

- Revision ID.
- Document ID.
- Parent revision.
- Timestamp.
- Contributor identity.
- Structured content.
- Change summary, when supplied.

Use optimistic concurrency control or an equivalent mechanism.

If two contributors edit the same revision concurrently:

- Detect the conflict.
- Preserve both contributions where practical.
- Show a clear conflict message.
- Avoid silent last-write-wins behavior.
- Allow intentional conflict resolution.

Restoring an old revision should create a new revision instead of deleting subsequent history.

Do not allow agent synchronization to overwrite unsaved human edits silently.

Offline agent updates must also respect revision checks when replayed.

---

# PART XI — COLLABORATION AND SCIENTIFIC GOVERNANCE

## 45. Contributor identities

Support contributor attribution for:

- Researcher.
- Antigravity.
- Codex.
- System or importer.
- Other explicitly configured local contributors if needed.

Do not automatically attribute an action to an agent based solely on an arbitrary process name.

Identify the source of reported attribution.

Local contributor identities are an application-level collaboration mechanism, not a guarantee against a malicious process running with the same operating-system privileges.

Document the actual trust boundaries.

---

## 46. Editable versus protected content

The researcher and authorized agents may edit:

- Research pages.
- Theory explanations.
- Scientific discussions.
- Personal notes.
- Presentation content.
- Meeting notes.
- Research tasks.
- Proposed decisions.
- Responses to reviewer findings.

They must not modify through Lab:

- Raw datasets.
- Dataset splits.
- Original scientific predictions.
- Original experimental metrics.
- Model checkpoints.
- Protected historical reports.
- Original reviewer findings.
- Research source code.

Provide source links and read-only viewers where appropriate.

---

## 47. Research approval system

Implement a clear approval workflow for substantive scientific decisions.

Examples requiring human approval:

- Changing the official research question.
- Changing the working research title where it represents an approved direction.
- Changing scientific hypotheses.
- Changing accepted methodology.
- Changing official scientific conclusions.
- Marking a major methodological issue as resolved.
- Authorizing a new scientific experiment.
- Changing the status of a formal research decision.

An agent may propose a change.

A proposed change must contain:

- Proposed action or statement.
- Existing statement, if applicable.
- Reason.
- Supporting evidence.
- Contributor.
- Timestamp.
- Affected research records.

Support states such as:

- Proposed.
- Under review.
- Approved.
- Rejected.
- Superseded.

The researcher must retain the final decision.

The approval state must be protected against ordinary agent content-update operations.

Do not implement automatic approval.

Approval of a research decision within Lab must not automatically execute an experiment.

---

## 48. Activity feed

Create a persistent activity feed covering:

- Agent sessions.
- Research page creation.
- Page revisions.
- Artifact registration.
- Experimental result imports.
- Findings.
- Proposed decisions.
- Human approvals.
- Presentation updates.
- Meeting records.
- Backup or migration events where appropriate.

Provide filters by contributor, date, and activity type.

Display actual events only.

Do not populate the activity feed with fictional agent actions.

---

# PART XII — PRESENTATION STUDIO

## 49. Presentation vision

Presentation Studio must replace routine PowerPoint creation for supervisor meetings.

Implement a hybrid interactive presentation system.

It should combine:

- Structured slide sequences.
- Editable content.
- Interactive scientific visualizations.
- Linked research evidence.
- Speaker notes.
- Fullscreen presentation.
- Historical snapshots.

Do not implement only a scrolling dashboard and call it presentation mode.

---

## 50. Presentation editor

Provide:

- Presentation creation.
- Presentation duplication.
- Presentation renaming.
- Slide creation and deletion.
- Slide reordering.
- Slide thumbnails.
- 16:9 slide canvas.
- Editable titles.
- Editable narrative.
- Scientific content blocks.
- Layout templates.
- Speaker notes.
- Preview.
- Presentation revision history.

Use reusable layout templates such as:

- Title slide.
- Section introduction.
- Text and figure.
- Two-column comparison.
- Scientific chart.
- Dataset gallery.
- Metric comparison.
- Methodology pipeline.
- Scientific findings.
- Limitations and discussion.
- Meeting conclusions.

Do not attempt to reproduce every PowerPoint feature.

Prioritize reliable academic presentation workflows.

---

## 51. Interactive scientific slide blocks

Support embedding:

- Experiment metrics.
- Interactive scientific charts.
- Confusion matrices.
- Dataset images.
- Image comparisons.
- Anomaly heatmaps.
- Equations.
- Literature references.
- Reviewer findings.
- Research claims.
- Research timelines.
- Available live session information.

For example, a slide about EXP003 should allow selecting a photometric condition and seeing the corresponding actual stored metrics.

Changing an interactive filter must not modify the underlying scientific source data.

All slide evidence must retain source attribution.

---

## 52. Presentation mode

Provide:

- Fullscreen display.
- Clear slide progression.
- Keyboard navigation.
- Previous and next controls.
- Slide number.
- Presentation overview or slide selector.
- Escape to exit.
- Readable scientific labels.
- Projector-friendly typography.
- Appropriate responsive scaling.

Avoid clipping at common desktop resolutions.

Provide a presenter-friendly way to access speaker notes without exposing private notes unintentionally on the projected slide.

---

## 53. Evidence drill-down

Implement direct navigation from presentation content to supporting evidence.

Examples:

- Metric card to experiment details.
- Chart point to condition results.
- Image to Image Inspector.
- Claim to Scientific Review.
- Citation to Literature.
- Pipeline stage to source code.

When returning from evidence exploration, restore the presentation position and relevant interactive state.

This is a major acceptance requirement.

---

## 54. Live and Snapshot presentation sources

Support two presentation data modes.

### Live mode

Reads current available research artifacts.

Useful for exploratory demonstrations and active research discussions.

Clearly indicate that content may change.

### Snapshot mode

Uses a frozen presentation and frozen supporting evidence.

This is the preferred default for formal supervisor meetings.

A snapshot must preserve:

- Slide content.
- Slide order.
- Speaker notes.
- Referenced metric values.
- Chart data.
- Required images.
- Referenced figures.
- Relevant evidence identifiers.
- Artifact versions or content hashes.
- Snapshot creation timestamp.
- Associated meeting when applicable.

A mutable file path alone is not sufficient to guarantee reproducibility.

Use immutable content references or store the required evidence inside the snapshot.

Do not unnecessarily duplicate entire datasets.

---

## 55. PDF export

Provide a reliable static PDF export for presentations and suitable research documents.

The exported document should include:

- Rendered content.
- Scientific charts.
- Images.
- Equations.
- Source references.
- Presentation titles.
- Page or slide numbers where appropriate.

Interactive controls should be rendered as meaningful static content representing their selected state.

Do not claim that a PDF preserves interactive behavior.

Use locally available rendering capabilities.

Verify actual PDF output rather than merely exposing an export button.

---

## 56. Initial supervisor presentation

Create at least one fully populated, editable English presentation based on the verified current research state.

Suggested sequence:

1. Research background.
2. Initial research and topic transition.
3. Supervisor guidance and research scope refinement.
4. Casting Product dataset selection.
5. Normal-only experimental protocol.
6. Simplified PatchCore methodology.
7. EXP001 baseline results.
8. Dataset integrity and reproducibility.
9. EXP002 photometric investigation.
10. EXP003 stress-test design.
11. Key robustness results.
12. Image-level failure examples.
13. Independent scientific review.
14. Additional scientific insights.
15. Corrected scientific interpretations.
16. Current limitations.
17. Discussion questions for the supervisor.
18. Current research status and pending decisions.

Use verified source evidence.

Do not invent supervisor feedback.

Do not present proposed future mitigation as completed research.

Do not overstate the research gap.

The presentation should be ready to use after migration and verification.

---

# PART XIII — SUPERVISOR MEETINGS

## 57. Digital academic logbook

Implement a persistent meeting management module.

Each meeting should support:

- Meeting date.
- Supervisor name, if supplied.
- Meeting title.
- Agenda.
- Associated presentation.
- Research status.
- Discussion notes.
- Supervisor feedback.
- Requested revisions.
- Research decisions.
- Action items.
- Target dates when specified.
- Related scientific evidence.
- Historical snapshot.
- Follow-up status.

Allow editable meeting records.

Preserve revision history.

Do not automatically generate fictional meetings.

Do not invent supervisor statements based on general research context.

### Initial meeting preparation

Create a draft agenda for the next supervisor discussion based on actual research findings.

Include topics such as:

- Dataset suitability.
- Simplified PatchCore implementation.
- Baseline performance.
- Photometric stress-test results.
- Important reviewer corrections.
- Research scope.
- Research contribution.
- Questions requiring supervisor guidance.

Label the agenda as a draft until the researcher confirms it.

---

# PART XIV — HISTORICAL RESEARCH MIGRATION

## 58. Discovery phase

Before populating the application, inventory relevant research files within approved directories.

Prioritize:

- Research master documents.
- Research proposals.
- Supervisor progress reports.
- Existing presentations.
- Experimental reports.
- Research decision logs.
- Experiment logs.
- Literature registers.
- Dataset manifests.
- Prediction tables.
- Metric files.
- Review reports.
- Evidence manifests.
- Scientific figures.

Identify which records are:

- Historical.
- Current.
- Superseded.
- Corrected.
- Verified.
- Exploratory.
- Incomplete.

Do not indiscriminately scan unrelated personal files.

---

## 59. Migration principles

All newly authored Lab content must be in English.

Historical Indonesian documents must be preserved unchanged.

Where useful, create English summaries or translated representations linked to the original source.

Do not silently alter the meaning of original documents.

Do not treat historical claims as correct merely because they appear in an earlier report.

Where later review corrected a claim, display the original statement and the corrected interpretation.

Do not invent missing experiments, numerical results, research decisions, or dates.

If evidence is missing, use an explicit unavailable state.

### Migration idempotency

Running the migration again should not duplicate every page, experiment, artifact, or historical record.

Use stable import identifiers and source hashes.

Do not overwrite human-edited pages during routine migration.

Provide an explicit refresh or reconciliation workflow for imported source changes.

---

## 60. Initial application content

Lab must not be delivered as an empty application.

Populate it with the available research history and current research.

At minimum, create meaningful, evidence-linked content for:

- Research Overview.
- Research Journey.
- Current research question.
- Dataset documentation.
- Theory foundations.
- Actual methodology.
- Literature review.
- EXP001.
- AUDIT002.
- EXP002.
- EXP003.
- Independent Scientific Review.
- Scientific insights.
- Limitations.
- Research decisions.
- Supervisor presentation draft.
- Supervisor meeting agenda draft.

Any missing historical content must appear in a migration gap report.

---

# PART XV — SECURITY, PRIVACY, AND RELIABILITY

## 61. Local security

Despite localhost deployment, implement appropriate security protections.

### Network

- Loopback-only binding.
- Restrictive origin policy.
- Appropriate Host-header validation.
- Safe WebSocket origin handling.
- No public network exposure.

### Agent authentication

Use local integration tokens or an equivalent restricted mechanism.

Separate agent contribution permissions from human approval permissions.

Do not commit tokens or secrets to source control.

Do not expose tokens in logs, screenshots, or exports.

### Filesystem access

- Approved research roots only.
- Canonical path validation.
- Prevent path traversal.
- Consider Windows junctions and symbolic links.
- Handle drive-letter aliases and SUBST mappings.
- Reject unauthorized paths.
- Do not expose arbitrary file reads.

Validate paths at the point of use.

### Content safety

- Escape untrusted log output.
- Sanitize imported rich content.
- Prevent executable scripts in imported Markdown or HTML.
- Do not execute code embedded inside research documents.
- Treat imported files and agent messages as untrusted data.
- Enforce file type and size restrictions.
- Avoid unsafe deserialization.

Never load arbitrary pickle files or model checkpoints merely to display metadata.

If a file format cannot be handled safely, provide a read-only metadata representation or an unavailable state.

---

## 62. Privacy

Lab must not monitor:

- Browser history.
- Personal documents.
- Passwords.
- Authentication credentials.
- Unrelated private communication.
- Unrelated process command lines.
- Internal agent reasoning.
- Unapproved directories.

Sanitize command metadata, environment information, and captured logs when appropriate.

Provide understandable warnings about the limits of automatic secret redaction.

Do not claim that redaction can guarantee removal of every possible secret.

---

## 63. Dataset license and distribution

Inspect the verified dataset license documentation.

The current research documentation indicates a restrictive Creative Commons license, including a NoDerivatives condition.

Keep Lab private and local.

Do not publish dataset images, transformed images, or restricted artifacts to external services.

Do not implement automatic cloud uploads.

Preserve attribution.

Do not assume that local storage or academic usage automatically resolves every licensing concern.

Document relevant restrictions and unresolved questions.

---

## 64. Reliability

Implement:

- Database migrations.
- Backup and restore procedures.
- Graceful error handling.
- Startup diagnostics.
- Service health checks.
- WebSocket reconnection.
- Event replay.
- Artifact cache invalidation.
- Corrupted or invalid file handling.
- Bounded background service resource usage.
- Recovery after unexpected shutdown.

Use transaction-safe database operations.

Provide meaningful error messages.

Do not swallow important exceptions.

Do not represent an unavailable service as healthy.

---

# PART XVI — IMPLEMENTATION ROADMAP

## 65. Phase 0 — Discovery and feasibility

Begin by inspecting the environment.

Determine:

- Available project directories.
- Actual historical research files.
- Research artifact formats.
- Existing protected file manifests.
- Python availability.
- Node.js availability.
- Package manager availability.
- Windows environment characteristics.
- GPU monitoring compatibility.
- Available Antigravity integration mechanisms.
- Existing Lab files, if any.

Create:

`docs/ENVIRONMENT_AND_FEASIBILITY.md`

`docs/RESEARCH_ARTIFACT_INVENTORY.md`

`docs/PROTECTED_SOURCE_MANIFEST.json`

`docs/IMPLEMENTATION_PLAN.md`

Identify real blockers and missing sources.

Do not merely copy the assumptions in this prompt.

Acceptance gate:

- Research sources identified.
- Protected boundaries established.
- Required environment understood.
- Implementation plan created.
- No scientific experiment executed.

---

## 66. Phase 1 — Application foundation

Implement:

- Frontend structure.
- Backend structure.
- Database and migrations.
- Application shell.
- Navigation.
- Design tokens.
- Core API.
- Local server startup.
- Error handling.
- Windows launcher.

Acceptance gate:

- Lab launches successfully.
- Browser connects to the backend.
- Database initializes.
- Navigation works.
- Restart preserves application state.

---

## 67. Phase 2 — Scientific data and historical migration

Implement:

- Artifact registry.
- Data adapters.
- Research inventory.
- Historical importer.
- Dataset metadata loader.
- Experiment mappings.
- Reviewer data loader.
- Source verification.

Acceptance gate:

- Actual research data is imported.
- Historical and active research are correctly distinguished.
- Metrics match verified artifacts.
- Missing sources are disclosed.
- No fabricated data exists.

---

## 68. Phase 3 — Scientific research workspace

Implement:

- Overview.
- Research Journey.
- Dataset Explorer.
- Theory.
- Methodology.
- Literature.
- Experiment Tracker.
- Results Explorer.
- Image Inspector.
- Scientific Review.

Acceptance gate:

- Actual dataset images are accessible.
- Filters and counts are correct.
- Scientific visualizations use validated sources.
- Evidence navigation works.
- Reviewer corrections are displayed.

---

## 69. Phase 4 — Collaborative editor

Implement:

- Research page editor.
- Standard blocks.
- Scientific blocks.
- Autosave.
- Page hierarchy.
- Revision history.
- Conflict detection.
- Agent contribution API.
- Approval workflow.
- Global search.

Acceptance gate:

- Pages can be created and edited.
- Content survives restart.
- Linked scientific blocks render correctly.
- Concurrent editing conflicts are detected.
- Agent contributions are attributed.
- Protected evidence cannot be modified through the editor.

---

## 70. Phase 5 — Live Laboratory

Implement:

- System telemetry.
- Relevant process monitoring.
- Connected terminal logs.
- Research session views.
- Activity feed.
- File watching.
- Live scientific visualization.

Acceptance gate:

- Actual hardware measurements are displayed.
- Connected process lifecycle is tracked.
- Logs arrive in near real time.
- New approved artifacts are detected.
- Unavailable data is reported correctly.

---

## 71. Phase 6 — Hybrid agent integration

Implement:

- Lab Bridge SDK.
- Lab Bridge CLI.
- Durable outbox.
- Event ingestion.
- Retry.
- Deduplication.
- Offline synchronization.
- Agent documentation.
- Integration templates.

Acceptance gate:

- Events survive backend downtime.
- Replay does not duplicate events.
- Invalid events are rejected.
- Connected commands provide real logs.
- A harmless integration demonstration works.
- Actual Antigravity compatibility is established or its limitations are clearly documented.

---

## 72. Phase 7 — Presentation and academic management

Implement:

- Presentation Studio.
- Interactive slide blocks.
- Fullscreen presentation.
- Speaker notes.
- Evidence drill-down.
- Snapshot system.
- PDF export.
- Supervisor meeting records.

Acceptance gate:

- Editable presentation creation works.
- Actual scientific blocks render.
- Presentation navigation works.
- Evidence drill-down returns correctly.
- Snapshots reproduce frozen content.
- PDF exports are valid.
- Meeting records persist.

---

## 73. Phase 8 — Quality assurance and delivery

Perform:

- Backend tests.
- Frontend tests.
- End-to-end browser tests.
- Integration tests.
- Scientific consistency tests.
- Security tests.
- Restart tests.
- Offline recovery tests.
- Database backup and restore tests.
- Visual review.
- Performance measurements.
- Protected source integrity verification.

Fix confirmed application defects within the agreed scope.

Do not hide failures.

Do not mark incomplete functionality as completed.

If the entire scope cannot be completed in a single execution session, persist the implementation status, clearly identify working features and blockers, and leave the repository in a coherent state.

Do not substitute nonfunctional placeholders for unfinished core functionality.

---

# PART XVII — ACCEPTANCE TESTING

## 74. Mandatory functional tests

Create executable tests and document their results.

### Application

- Windows launcher starts the application.
- Application opens at the correct localhost address.
- All implemented navigation routes work.
- Core functionality operates without internet.
- Restart preserves database state.
- Failure states are understandable.

### Dataset

- Dataset totals match source manifests.
- Normal and defective counts match.
- Train, validation, and test filters match.
- Image search resolves actual image IDs.
- Images match their metadata.
- Missing images produce an appropriate error.
- Similarity candidates are not misrepresented as confirmed physical duplicates.

### Scientific results

- EXP001 metrics match verified evidence.
- Confusion matrix totals match.
- AUROC and AP units are correct.
- EXP003 unique condition count is correct.
- Reference condition is not counted as three independent conditions.
- Selected condition metrics match the actual condition.
- Prediction transitions match source records.
- Heatmap and image IDs match.
- Reviewed corrections are preserved.

### Workspace

- Page creation works.
- Page editing works.
- Autosave persists.
- Reordering works.
- Revision history works.
- Restoring a revision works.
- Agent attribution works.
- Concurrent edits do not silently overwrite each other.
- Scientific blocks preserve source integrity.

### Live monitoring

- CPU readings are real.
- RAM readings are real.
- Supported GPU readings are real.
- Unsupported readings are explicitly unavailable.
- Registered process identity is stable.
- Connected terminal output streams.
- Process exit status is correctly recorded.
- Stale sessions are identified.
- Missing progress does not produce fake progress.

### Hybrid integration

- Events persist while backend is stopped.
- Pending events synchronize after restart.
- Duplicate event IDs do not duplicate records.
- Invalid events are rejected.
- Out-of-order events are handled.
- Interrupted writes do not corrupt the queue.
- Offline page updates respect revision conflicts.
- Agent-originated decision proposals remain unapproved until human action.

### Presentation

- Slides are editable.
- Slide order persists.
- Interactive charts function.
- Presentation fullscreen works.
- Keyboard navigation works.
- Evidence drill-down works.
- Returning restores presentation state.
- Snapshot remains consistent after source data changes.
- PDF export contains meaningful content.

### Security

- Service is not publicly bound.
- Unauthorized paths are rejected.
- Path traversal attempts fail.
- Protected source files cannot be modified through Lab.
- Agent APIs cannot approve protected decisions.
- No browser-accessible arbitrary command execution exists.
- No process termination endpoint exists.
- Unrelated private files are not indexed.
- Untrusted document and terminal content is not executed.

---

## 75. Scientific integrity validation

Perform a final consistency check against the actual research sources.

Specifically validate:

- The primary dataset composition.
- The normal-only learning protocol.
- The correct active experiment IDs.
- Baseline confusion matrix.
- Baseline threshold.
- Baseline AUROC.
- The 15 unique EXP003 conditions.
- The 13,050 reported image-condition inferences.
- Independent review finding counts.
- Corrected scientific claims.
- Current unresolved limitations.
- The distinction between completed execution and scientific verification.
- The absence of unauthorized EXP004 results.

Document rounding differences and source disagreements.

Do not conceal discrepancies.

---

## 76. User experience validation

Use actual browser testing and visual inspection.

Inspect at representative desktop resolutions, including approximately:

- 1280 × 720.
- 1366 × 768.
- 1920 × 1080.

Verify:

- Sidebar usability.
- Content readability.
- Chart labels.
- Table overflow.
- Image gallery behavior.
- Block editor interactions.
- Presentation canvas scaling.
- Keyboard navigation.
- Empty states.
- Error states.
- Live monitoring layout.

Capture screenshots of the implemented application.

Screenshots must represent actual working application pages, not separate design mockups.

---

## 77. Performance validation

Measure appropriate performance characteristics.

Include:

- Application startup.
- Initial page load.
- Dataset gallery responsiveness.
- Search responsiveness.
- Event ingestion.
- Live monitoring update behavior.
- CPU overhead.
- Memory usage.
- Database growth.
- Large log handling.
- Snapshot generation.

Record measurements and test conditions.

Do not invent performance benchmarks.

Optimize obvious bottlenecks.

Prioritize keeping Lab responsive without interfering with local research work.

---

# PART XVIII — REQUIRED DOCUMENTATION AND DELIVERABLES

## 78. Application documentation

Create the following documentation inside the Lab directory.

### Main documentation

- `README.md`
- `AGENTS.md`
- `LAB_INTEGRATION.md`
- `docs/PRODUCT_SPECIFICATION.md`
- `docs/ARCHITECTURE.md`
- `docs/IMPLEMENTATION_PLAN.md`
- `docs/ARCHITECTURE_DECISIONS.md`
- `docs/DATABASE_SCHEMA.md`
- `docs/API_REFERENCE.md`
- `docs/EVENT_SCHEMA.md`
- `docs/SECURITY_MODEL.md`

### Research integration

- `docs/RESEARCH_ARTIFACT_INVENTORY.md`
- `docs/HISTORICAL_MIGRATION_REPORT.md`
- `docs/RESEARCH_SOURCE_MAPPING.md`
- `docs/SCIENTIFIC_DATA_VALIDATION.md`
- `docs/RESEARCH_INTEGRITY_POLICY.md`

### Agent integration

- `docs/ANTIGRAVITY_INTEGRATION_GUIDE.md`
- `docs/CODEX_INTEGRATION_GUIDE.md`
- `docs/AGENT_TASK_TEMPLATE.md`
- `docs/LAB_BRIDGE_CLI_REFERENCE.md`
- `docs/LAB_BRIDGE_SDK_REFERENCE.md`

### Operations

- `docs/INSTALLATION_GUIDE.md`
- `docs/USER_GUIDE.md`
- `docs/PRESENTATION_GUIDE.md`
- `docs/BACKUP_AND_RESTORE.md`
- `docs/TROUBLESHOOTING.md`

### Verification

- `docs/ENVIRONMENT_AND_FEASIBILITY.md`
- `docs/TEST_REPORT.md`
- `docs/SECURITY_TEST_REPORT.md`
- `docs/PERFORMANCE_REPORT.md`
- `docs/ACCEPTANCE_CHECKLIST.md`
- `docs/IMPLEMENTATION_STATUS.md`
- `docs/KNOWN_LIMITATIONS.md`
- `docs/FINAL_DELIVERY_REPORT.md`

These files must contain substantive and accurate information.

Do not generate empty documentation solely to satisfy filenames.

---

## 79. AGENTS.md requirements

Create an agent-facing operational instruction file.

It must explain:

- What Lab is.
- Approved project scope.
- Monitoring-only boundaries.
- Protected research directories.
- Editable application directories.
- Research integrity rules.
- Agent contribution protocol.
- Event reporting.
- Artifact registration.
- Workspace collaboration.
- Scientific approval requirements.
- How to avoid duplicating or corrupting records.
- How to perform tests.
- How to document incomplete work.

Future coding agents must be able to understand how to contribute to Lab without reconstructing the entire architecture from scratch.

Do not include confidential tokens or credentials.

---

## 80. Future research agent prompt template

Provide a reusable integration instruction that the researcher can append to future scientific research prompts.

It should be concise enough for routine use.

It must instruct the future research agent to:

- Read Lab integration documentation.
- Register an authorized research session.
- Report actual task stages.
- Connect relevant command executions.
- Persist structured progress events.
- Register generated scientific artifacts.
- Mark provisional metrics correctly.
- Update appropriate research pages.
- Preserve protected historical evidence.
- Report unresolved scientific questions.
- Propose decisions requiring human approval.
- Close the session accurately.

This template does not itself authorize any scientific experiment.

It must not automatically execute research tasks.

---

## 81. Final delivery report

At completion, provide an evidence-based report answering the following questions:

1. What was actually implemented?
2. Where is the application located?
3. How can the researcher launch it?
4. What research history was successfully migrated?
5. Which historical sources were missing?
6. Which scientific modules are fully functional?
7. Which editor features are functional?
8. Which monitoring capabilities work automatically?
9. Which capabilities require explicit Lab Bridge integration?
10. Was actual Antigravity integration demonstrated?
11. Was Codex-compatible integration demonstrated?
12. Can events survive backend downtime?
13. Can historical sessions be replayed?
14. Do scientific visualizations use actual research evidence?
15. Can the researcher create and deliver an interactive presentation?
16. Are presentation snapshots reproducible?
17. Does PDF export work?
18. Did all protected research artifacts remain unchanged?
19. Were any scientific experiments executed during implementation?
20. What tests were run?
21. Which tests passed?
22. Which tests failed?
23. What security limitations remain?
24. What performance limitations remain?
25. Which features remain incomplete?
26. What technical decisions were changed from this brief, and why?
27. What should the researcher know before using Lab in a supervisor meeting?

Provide a requirement-by-requirement acceptance matrix.

Use statuses such as:

- Implemented and tested.
- Implemented with limitations.
- Partially implemented.
- Blocked.
- Not implemented.
- Not applicable.

Do not claim 100% completion unless every applicable acceptance requirement has actually passed.

---

# PART XIX — DEFINITION OF DONE

## 82. Minimum usable delivery

Lab is considered ready for its intended use when the researcher can:

1. Launch it locally with the Windows launcher.
2. Navigate a clean Notion-inspired interface.
3. Review the complete available thesis history.
4. Explore actual dataset images.
5. Understand the scientific methodology.
6. Inspect verified experimental results.
7. Review independent scientific findings.
8. Create and edit research pages.
9. Preserve revisions.
10. Receive structured contributions from integrated AI agents.
11. Monitor actual connected local research processes.
12. Observe available real-time hardware telemetry.
13. Read connected terminal output.
14. Receive and synchronize structured research events.
15. Inspect historical research sessions.
16. Create interactive presentations.
17. Explore scientific evidence during presentations.
18. Return to the presentation afterward.
19. Save meeting notes.
20. Preserve presentation snapshots.
21. Export appropriate static documents or presentations.
22. Use core functionality without internet.
23. Trust that Lab has not modified protected scientific evidence.

A visually attractive application with fake data, nonfunctional controls, or simulated monitoring does not satisfy this definition.

---

## 83. Non-goals

Do not expand the project into:

- A commercial SaaS product.
- A public research platform.
- A multi-project management system.
- A cloud storage platform.
- A model training platform.
- An experiment orchestration engine.
- A remote terminal.
- A replacement for Antigravity.
- An AI chatbot application.
- A complete Notion clone.
- A complete PowerPoint clone.
- A factory inspection deployment system.

The goal is to build the specific personal scientific research workspace described in this brief.

---

# PART XX — EXECUTION INSTRUCTIONS

## 84. How to proceed

Begin with Phase 0.

Inspect the existing filesystem and research context.

Create an evidence-based implementation plan.

Then proceed through the implementation phases using the approved requirements.

Do not stop after writing a plan.

Do not stop after generating screenshots.

Do not stop after building the frontend.

Deliver an actual integrated application.

Use appropriate engineering judgment for ordinary implementation details.

When genuine technical constraints arise, attempt a compatible solution within the approved scope.

Do not repeatedly ask the researcher to choose insignificant implementation details.

However, do not make unauthorized decisions involving:

- Scientific research direction.
- Destructive filesystem changes.
- Exposure of private data.
- Modification of protected research sources.
- New experiment execution.
- Public network access.
- Removal of agreed core capabilities.

Maintain an implementation log throughout the work.

At each major phase:

1. Record what was implemented.
2. Run relevant tests.
3. Inspect actual outputs.
4. Fix application defects.
5. Record unresolved issues.
6. Preserve a coherent working state.

Keep all test and demonstration data clearly separated from actual scientific research records.

Never fabricate evidence to make the application appear complete.

---

## 85. Final instruction

Build Lab as a serious research environment.

The researcher should be able to open the application before a supervisor meeting and explain the entire thesis using the actual research evidence.

During future authorized research tasks, Antigravity should be able to report its activities to Lab using a reliable local integration protocol.

When the researcher studies previous experiments, Lab should provide access to their real methodology, actual images, verified metrics, scientific limitations, and historical decisions.

When new scientific findings are produced, Lab should preserve them with appropriate provenance and distinguish preliminary observations from verified conclusions.

The application should encourage scientific understanding, research transparency, reproducibility, and responsible human–AI collaboration.

Do not prioritize visual polish over functional correctness.

Do not prioritize automation over research integrity.

Do not prioritize impressive metrics over accurate scientific interpretation.

Do not begin EXP004.

**Begin the discovery and implementation of Lab now.**