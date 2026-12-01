-- Migration 001: Core Lab relational schema + FTS5 full-text search

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    applied_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value_json TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    updated_by TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS integration_identities (
    contributor_id TEXT PRIMARY KEY,
    display_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('human_owner', 'agent', 'system')),
    description TEXT NOT NULL,
    can_approve_decisions INTEGER NOT NULL DEFAULT 0,
    can_edit_workspace INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

-- =====================================================================
-- 1. Collaborative Block-Based Pages & Revisions
-- =====================================================================
CREATE TABLE IF NOT EXISTS research_pages (
    id TEXT PRIMARY KEY,
    slug TEXT UNIQUE NOT NULL,
    parent_id TEXT NULL REFERENCES research_pages(id) ON DELETE SET NULL,
    title TEXT NOT NULL,
    icon TEXT NOT NULL DEFAULT 'file-text',
    category TEXT NOT NULL DEFAULT 'note',
    sort_order INTEGER NOT NULL DEFAULT 0,
    is_archived INTEGER NOT NULL DEFAULT 0,
    is_system_seeded INTEGER NOT NULL DEFAULT 0,
    human_edited INTEGER NOT NULL DEFAULT 0,
    import_source_key TEXT NULL,
    import_source_hash TEXT NULL,
    current_revision INTEGER NOT NULL DEFAULT 1,
    blocks_json TEXT NOT NULL,
    plain_text TEXT NOT NULL DEFAULT '',
    created_by TEXT NOT NULL,
    updated_by TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_pages_parent_order ON research_pages(parent_id, sort_order);
CREATE INDEX IF NOT EXISTS idx_pages_archived ON research_pages(is_archived);

CREATE TABLE IF NOT EXISTS page_revisions (
    id TEXT PRIMARY KEY,
    page_id TEXT NOT NULL REFERENCES research_pages(id) ON DELETE CASCADE,
    revision_number INTEGER NOT NULL,
    parent_revision INTEGER NULL,
    title TEXT NOT NULL,
    blocks_json TEXT NOT NULL,
    contributor_id TEXT NOT NULL,
    change_summary TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    UNIQUE(page_id, revision_number)
);

CREATE INDEX IF NOT EXISTS idx_page_revisions_page ON page_revisions(page_id, revision_number DESC);

-- =====================================================================
-- 2. Historical Research Journey & Scientific Knowledge Base
-- =====================================================================
CREATE TABLE IF NOT EXISTS research_journeys (
    id TEXT PRIMARY KEY,
    sequence_order INTEGER NOT NULL,
    phase_code TEXT NOT NULL,
    title TEXT NOT NULL,
    period_label TEXT NOT NULL,
    is_historical_reconstructed INTEGER NOT NULL DEFAULT 1,
    objective TEXT NOT NULL,
    scientific_question TEXT NOT NULL,
    work_performed TEXT NOT NULL,
    methods_investigated_json TEXT NOT NULL,
    key_results_json TEXT NOT NULL,
    problems_encountered_json TEXT NOT NULL,
    decisions_made_json TEXT NOT NULL,
    decision_reasons TEXT NOT NULL,
    supporting_evidence_json TEXT NOT NULL,
    related_documents_json TEXT NOT NULL,
    related_experiments_json TEXT NOT NULL,
    remaining_limitations_json TEXT NOT NULL,
    status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS theory_concepts (
    id TEXT PRIMARY KEY,
    slug TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    sort_order INTEGER NOT NULL DEFAULT 0,
    level1_conceptual TEXT NOT NULL,
    level2_mathematical TEXT NOT NULL,
    level3_implementation TEXT NOT NULL,
    equations_json TEXT NOT NULL,
    code_references_json TEXT NOT NULL,
    limitations_note TEXT NOT NULL DEFAULT '',
    updated_by TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS methodology_stages (
    id TEXT PRIMARY KEY,
    stage_order INTEGER NOT NULL,
    title TEXT NOT NULL,
    summary TEXT NOT NULL,
    tensor_shapes TEXT NOT NULL,
    source_files_json TEXT NOT NULL,
    config_refs_json TEXT NOT NULL,
    artifacts_json TEXT NOT NULL,
    theory_concept_ids_json TEXT NOT NULL,
    finding_ids_json TEXT NOT NULL,
    limitations TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS literature_entries (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    authors TEXT NOT NULL,
    year INTEGER NULL,
    venue TEXT NOT NULL,
    doi TEXT NOT NULL DEFAULT '',
    url TEXT NOT NULL DEFAULT '',
    objective TEXT NOT NULL,
    dataset_used TEXT NOT NULL,
    method TEXT NOT NULL,
    training_protocol TEXT NOT NULL,
    evaluation_protocol TEXT NOT NULL,
    reported_results TEXT NOT NULL,
    limitations TEXT NOT NULL,
    relevance_to_thesis TEXT NOT NULL,
    review_status TEXT NOT NULL,
    claim_ids_json TEXT NOT NULL,
    local_reference_paths_json TEXT NOT NULL,
    is_code_repo INTEGER NOT NULL DEFAULT 0
);

-- =====================================================================
-- 3. Protected Dataset & Similarity Registry (Read-only Evidence Cache)
-- =====================================================================
CREATE TABLE IF NOT EXISTS dataset_collections (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    included_in_protocol INTEGER NOT NULL,
    image_count INTEGER NOT NULL,
    normal_count INTEGER NOT NULL,
    defective_count INTEGER NOT NULL,
    dimensions TEXT NOT NULL,
    image_format TEXT NOT NULL,
    license_name TEXT NOT NULL,
    source_url TEXT NOT NULL,
    notes TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dataset_images (
    image_id TEXT PRIMARY KEY,
    original_filename TEXT NOT NULL,
    relative_path TEXT NOT NULL,
    dataset_collection TEXT NOT NULL,
    ground_truth_class TEXT NOT NULL,
    numeric_label INTEGER NOT NULL,
    split TEXT NOT NULL,
    width INTEGER NOT NULL,
    height INTEGER NOT NULL,
    num_channels INTEGER NOT NULL,
    image_format TEXT NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    sha256 TEXT NOT NULL,
    decoded_pixel_hash TEXT NOT NULL,
    perceptual_hash TEXT NOT NULL,
    mean_intensity REAL NULL,
    std_intensity REAL NULL,
    min_intensity REAL NULL,
    max_intensity REAL NULL,
    fg_mean_intensity REAL NULL,
    fg_area_prop REAL NULL,
    dark_pixel_prop_lt50 REAL NULL,
    bright_pixel_prop_gt200 REAL NULL,
    histogram_entropy REAL NULL,
    exp001_score REAL NULL,
    exp001_predicted_label INTEGER NULL,
    exp001_outcome TEXT NULL,
    rejection_count_11 REAL NULL,
    rejection_count_all_15 REAL NULL,
    max_abs_delta REAL NULL
);

CREATE INDEX IF NOT EXISTS idx_dataset_split_class ON dataset_images(split, ground_truth_class);
CREATE INDEX IF NOT EXISTS idx_dataset_outcome ON dataset_images(exp001_outcome);
CREATE INDEX IF NOT EXISTS idx_dataset_filename ON dataset_images(original_filename);

CREATE TABLE IF NOT EXISTS dataset_similarity_pairs (
    pair_id TEXT PRIMARY KEY,
    image_id_1 TEXT NOT NULL,
    split_1 TEXT NOT NULL,
    class_1 TEXT NOT NULL,
    image_id_2 TEXT NOT NULL,
    split_2 TEXT NOT NULL,
    class_2 TEXT NOT NULL,
    phash_hamming_dist INTEGER NOT NULL,
    is_cross_split INTEGER NOT NULL,
    is_train_test INTEGER NOT NULL,
    is_cross_label INTEGER NOT NULL,
    pixel_mae_256 REAL NULL,
    ssim_unaligned REAL NULL,
    best_rot_ssim REAL NULL,
    best_rot_deg INTEGER NULL,
    backbone_cosine_sim REAL NULL,
    classification TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_sim_class ON dataset_similarity_pairs(classification, is_train_test);

-- =====================================================================
-- 4. Experiments, Results, & Artifact Registry
-- =====================================================================
CREATE TABLE IF NOT EXISTS artifacts (
    artifact_id TEXT PRIMARY KEY,
    logical_type TEXT NOT NULL,
    research_phase TEXT NOT NULL,
    experiment_id TEXT NULL,
    root_id TEXT NOT NULL,
    relative_path TEXT NOT NULL,
    file_format TEXT NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    modified_at TEXT NOT NULL,
    content_hash TEXT NOT NULL DEFAULT '',
    source_status TEXT NOT NULL,
    verification_status TEXT NOT NULL,
    state TEXT NOT NULL CHECK(state IN ('discovered','pending_validation','valid','invalid','missing','changed','superseded','verified','unavailable')),
    schema_info_json TEXT NOT NULL DEFAULT '{}',
    related_records_json TEXT NOT NULL DEFAULT '[]',
    import_warnings_json TEXT NOT NULL DEFAULT '[]',
    UNIQUE(root_id, relative_path)
);

CREATE INDEX IF NOT EXISTS idx_artifacts_exp ON artifacts(experiment_id, logical_type);

CREATE TABLE IF NOT EXISTS experiments (
    experiment_id TEXT PRIMARY KEY,
    canonical_code TEXT NOT NULL,
    physical_dir TEXT NOT NULL,
    research_phase TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    objective TEXT NOT NULL,
    research_question TEXT NOT NULL,
    hypotheses_json TEXT NOT NULL,
    executed_at TEXT NULL,
    agent_attribution TEXT NOT NULL,
    config_json TEXT NOT NULL,
    dataset_split_ref TEXT NOT NULL,
    model_ref TEXT NOT NULL,
    evaluation_protocol TEXT NOT NULL,
    metrics_summary_json TEXT NOT NULL,
    interpretation TEXT NOT NULL,
    verification_status TEXT NOT NULL,
    lifecycle_state TEXT NOT NULL CHECK(lifecycle_state IN (
        'proposed','awaiting_approval','authorized','running','interrupted',
        'failed','execution_completed','awaiting_verification','verified_with_limitations','reviewed','archived'
    )),
    is_historical INTEGER NOT NULL DEFAULT 0,
    is_authorized INTEGER NOT NULL DEFAULT 1,
    limitations_json TEXT NOT NULL,
    related_finding_ids_json TEXT NOT NULL,
    related_decision_ids_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS exp001_validation_scores (
    image_id TEXT PRIMARY KEY,
    original_filename TEXT NOT NULL,
    ground_truth_class TEXT NOT NULL,
    anomaly_score REAL NOT NULL,
    inference_time_ms REAL NULL
);

CREATE TABLE IF NOT EXISTS exp003_conditions (
    condition_id TEXT PRIMARY KEY,
    family TEXT NOT NULL,
    param REAL NOT NULL,
    is_reference INTEGER NOT NULL DEFAULT 0,
    flip_rate_vs_ref REAL NOT NULL,
    auroc REAL NOT NULL,
    ap REAL NOT NULL,
    accuracy REAL NOT NULL,
    balanced_accuracy REAL NOT NULL,
    precision_val REAL NOT NULL,
    recall_val REAL NOT NULL,
    specificity REAL NOT NULL,
    f1_val REAL NOT NULL,
    fpr REAL NOT NULL,
    fnr REAL NOT NULL,
    tn INTEGER NOT NULL,
    fp INTEGER NOT NULL,
    fn INTEGER NOT NULL,
    tp INTEGER NOT NULL,
    recomputed_auroc REAL NULL,
    notes TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS exp003_per_image_predictions (
    condition_id TEXT NOT NULL,
    image_id TEXT NOT NULL,
    family TEXT NOT NULL,
    param REAL NOT NULL,
    numeric_label INTEGER NOT NULL,
    original_score REAL NOT NULL,
    shifted_score REAL NOT NULL,
    signed_score_change REAL NOT NULL,
    abs_score_change REAL NOT NULL,
    rel_score_change REAL NOT NULL,
    fixed_threshold REAL NOT NULL,
    original_pred INTEGER NOT NULL,
    shifted_pred INTEGER NOT NULL,
    prediction_flipped INTEGER NOT NULL,
    sh_mean_01 REAL NULL,
    sh_std_01 REAL NULL,
    clip_low REAL NULL,
    clip_high REAL NULL,
    ssim_vs_orig REAL NULL,
    PRIMARY KEY (condition_id, image_id)
);

CREATE INDEX IF NOT EXISTS idx_exp003_img ON exp003_per_image_predictions(image_id, condition_id);

CREATE TABLE IF NOT EXISTS exp003_statistics_bundle (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    table_name TEXT NOT NULL,
    row_json TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_exp003_bundle_tbl ON exp003_statistics_bundle(table_name);

CREATE TABLE IF NOT EXISTS exp002_statistics_bundle (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    table_name TEXT NOT NULL,
    row_json TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_exp002_bundle_tbl ON exp002_statistics_bundle(table_name);

CREATE TABLE IF NOT EXISTS historical_phase_benchmarks (
    id TEXT PRIMARY KEY,
    phase_code TEXT NOT NULL,
    title TEXT NOT NULL,
    dataset_name TEXT NOT NULL,
    summary_metrics_json TEXT NOT NULL,
    source_artifact_path TEXT NOT NULL,
    notes TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS raw_anomaly_map_refs (
    id TEXT PRIMARY KEY,
    tag TEXT NOT NULL,
    image_id TEXT NOT NULL,
    condition_id TEXT NOT NULL,
    npz_relative_path TEXT NOT NULL,
    panel_relative_path TEXT NULL,
    orig_score REAL NULL,
    shifted_score REAL NULL,
    raw_patch_orig_max REAL NULL,
    raw_patch_shifted_max REAL NULL,
    smoothed_orig_max REAL NULL,
    smoothed_shifted_max REAL NULL,
    patch_rank_spearman REAL NULL,
    top1_patch_changed INTEGER NULL
);

-- =====================================================================
-- 5. Independent Scientific Review & Governance Decisions
-- =====================================================================
CREATE TABLE IF NOT EXISTS review_findings (
    finding_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    severity TEXT NOT NULL,
    issue_status TEXT NOT NULL,
    evidence TEXT NOT NULL,
    source_path TEXT NOT NULL,
    source_line TEXT NOT NULL,
    source_statement TEXT NOT NULL,
    reproduction_procedure TEXT NOT NULL,
    affected_experiments TEXT NOT NULL,
    scientific_consequences TEXT NOT NULL,
    confidence TEXT NOT NULL,
    recommended_corrective_action TEXT NOT NULL,
    necessary_before_professor_meeting TEXT NOT NULL,
    necessary_before_final_thesis TEXT NOT NULL,
    resolution_status TEXT NOT NULL DEFAULT 'open'
);

CREATE TABLE IF NOT EXISTS finding_responses (
    id TEXT PRIMARY KEY,
    finding_id TEXT NOT NULL REFERENCES review_findings(finding_id) ON DELETE CASCADE,
    contributor_id TEXT NOT NULL,
    response_text TEXT NOT NULL,
    proposed_resolution_status TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS review_claims (
    claim_id TEXT PRIMARY KEY,
    original_claim TEXT NOT NULL,
    claim_origin TEXT NOT NULL,
    source_path TEXT NOT NULL,
    source_line TEXT NOT NULL,
    evidence TEXT NOT NULL,
    evidence_files TEXT NOT NULL,
    verification_status TEXT NOT NULL,
    confidence TEXT NOT NULL,
    implications TEXT NOT NULL,
    missing_evidence TEXT NOT NULL,
    severity TEXT NOT NULL,
    suggested_corrected_wording TEXT NOT NULL,
    human_acceptance_status TEXT NOT NULL DEFAULT 'pending_review'
);

CREATE TABLE IF NOT EXISTS review_insights (
    insight_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    observation TEXT NOT NULL,
    supporting_analysis TEXT NOT NULL,
    interpretation TEXT NOT NULL,
    alternative_explanations TEXT NOT NULL,
    confidence TEXT NOT NULL,
    limitations TEXT NOT NULL,
    relevance_to_thesis TEXT NOT NULL,
    evidence_refs_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS review_qa (
    qa_id INTEGER PRIMARY KEY,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'thesis_defense'
);

CREATE TABLE IF NOT EXISTS research_decisions (
    decision_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    proposed_statement TEXT NOT NULL,
    existing_statement TEXT NOT NULL DEFAULT '',
    reason TEXT NOT NULL,
    supporting_evidence_json TEXT NOT NULL,
    affected_records_json TEXT NOT NULL,
    proposed_by TEXT NOT NULL,
    proposed_at TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('proposed','under_review','approved','rejected','superseded')),
    decided_by TEXT NULL,
    decided_at TEXT NULL,
    decision_notes TEXT NOT NULL DEFAULT '',
    is_historical INTEGER NOT NULL DEFAULT 0
);

-- =====================================================================
-- 6. Live Laboratory, Sessions, Events, Processes, Logs & Telemetry
-- =====================================================================
CREATE TABLE IF NOT EXISTS agent_sessions (
    session_id TEXT PRIMARY KEY,
    agent_id TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    objective TEXT NOT NULL DEFAULT '',
    experiment_id TEXT NULL,
    session_kind TEXT NOT NULL DEFAULT 'live_bridge',
    is_reconstructed INTEGER NOT NULL DEFAULT 0,
    is_integration_test INTEGER NOT NULL DEFAULT 0,
    sanitized_prompt_ref TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL CHECK(status IN ('live','idle','running','completed','failed','interrupted','stale','disconnected','unknown')),
    current_stage TEXT NOT NULL DEFAULT '',
    progress_processed INTEGER NULL,
    progress_total INTEGER NULL,
    progress_unit TEXT NOT NULL DEFAULT '',
    started_at TEXT NOT NULL,
    ended_at TEXT NULL,
    last_heartbeat_at TEXT NULL,
    last_event_at TEXT NULL,
    metadata_json TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS events (
    event_id TEXT PRIMARY KEY,
    schema_version TEXT NOT NULL,
    session_id TEXT NOT NULL,
    producer_id TEXT NOT NULL,
    sequence INTEGER NOT NULL,
    occurred_at TEXT NOT NULL,
    ingested_at TEXT NOT NULL,
    agent TEXT NOT NULL,
    event_type TEXT NOT NULL,
    payload_json TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_events_session_seq ON events(session_id, sequence, occurred_at);
CREATE INDEX IF NOT EXISTS idx_events_type ON events(event_type, ingested_at DESC);

CREATE TABLE IF NOT EXISTS processes (
    process_record_id TEXT PRIMARY KEY,
    pid INTEGER NOT NULL,
    create_time REAL NOT NULL,
    session_id TEXT NULL REFERENCES agent_sessions(session_id) ON DELETE SET NULL,
    agent_id TEXT NULL,
    process_name TEXT NOT NULL,
    working_dir TEXT NOT NULL DEFAULT '',
    sanitized_cmdline TEXT NOT NULL DEFAULT '',
    classification TEXT NOT NULL CHECK(classification IN ('explicitly_registered','candidate_research','confirmed_research','unrelated')),
    status TEXT NOT NULL CHECK(status IN ('running','exited','interrupted','unknown')),
    started_at TEXT NOT NULL,
    ended_at TEXT NULL,
    exit_code INTEGER NULL
);

CREATE INDEX IF NOT EXISTS idx_proc_session ON processes(session_id, status);

CREATE TABLE IF NOT EXISTS log_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    process_record_id TEXT NULL,
    stream TEXT NOT NULL CHECK(stream IN ('stdout','stderr','system')),
    severity TEXT NOT NULL CHECK(severity IN ('info','warning','error','debug')),
    message TEXT NOT NULL,
    occurred_at TEXT NOT NULL,
    ingested_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_logs_session ON log_entries(session_id, id DESC);

CREATE TABLE IF NOT EXISTS live_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    experiment_id TEXT NULL,
    metric_name TEXT NOT NULL,
    metric_value REAL NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('provisional','final','diagnostic')),
    step INTEGER NULL,
    sample_count INTEGER NULL,
    class_counts_json TEXT NOT NULL DEFAULT '{}',
    recorded_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS telemetry_samples (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recorded_at TEXT NOT NULL,
    cpu_percent REAL NOT NULL,
    cpu_logical_cores INTEGER NOT NULL,
    ram_used_bytes INTEGER NOT NULL,
    ram_total_bytes INTEGER NOT NULL,
    ram_percent REAL NOT NULL,
    gpu_available INTEGER NOT NULL,
    gpu_name TEXT NULL,
    gpu_util_percent REAL NULL,
    vram_used_bytes INTEGER NULL,
    vram_total_bytes INTEGER NULL,
    gpu_temp_c REAL NULL,
    gpu_unavailable_reason TEXT NULL,
    disk_f_free_bytes INTEGER NULL,
    disk_f_total_bytes INTEGER NULL
);

CREATE TABLE IF NOT EXISTS activity_feed (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    activity_type TEXT NOT NULL,
    contributor_id TEXT NOT NULL,
    summary TEXT NOT NULL,
    entity_type TEXT NOT NULL DEFAULT '',
    entity_id TEXT NOT NULL DEFAULT '',
    metadata_json TEXT NOT NULL DEFAULT '{}',
    occurred_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_activity_time ON activity_feed(occurred_at DESC);

-- =====================================================================
-- 7. Presentation Studio, Snapshots & Supervisor Meetings
-- =====================================================================
CREATE TABLE IF NOT EXISTS presentations (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    subtitle TEXT NOT NULL DEFAULT '',
    description TEXT NOT NULL DEFAULT '',
    default_mode TEXT NOT NULL DEFAULT 'live',
    current_revision INTEGER NOT NULL DEFAULT 1,
    created_by TEXT NOT NULL,
    updated_by TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS slides (
    id TEXT PRIMARY KEY,
    presentation_id TEXT NOT NULL REFERENCES presentations(id) ON DELETE CASCADE,
    slide_order INTEGER NOT NULL,
    layout TEXT NOT NULL,
    title TEXT NOT NULL,
    subtitle TEXT NOT NULL DEFAULT '',
    blocks_json TEXT NOT NULL,
    speaker_notes TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_slides_pres ON slides(presentation_id, slide_order);

CREATE TABLE IF NOT EXISTS presentation_revisions (
    id TEXT PRIMARY KEY,
    presentation_id TEXT NOT NULL REFERENCES presentations(id) ON DELETE CASCADE,
    revision_number INTEGER NOT NULL,
    title TEXT NOT NULL,
    slides_json TEXT NOT NULL,
    contributor_id TEXT NOT NULL,
    change_summary TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    UNIQUE(presentation_id, revision_number)
);

CREATE TABLE IF NOT EXISTS snapshots (
    id TEXT PRIMARY KEY,
    presentation_id TEXT NOT NULL,
    title TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT '',
    snapshot_dir TEXT NOT NULL,
    manifest_json TEXT NOT NULL,
    created_by TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS meetings (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    meeting_date TEXT NULL,
    supervisor_name TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL CHECK(status IN ('draft','scheduled','completed','archived')),
    presentation_id TEXT NULL,
    snapshot_id TEXT NULL,
    research_status_summary TEXT NOT NULL DEFAULT '',
    agenda_json TEXT NOT NULL,
    discussion_notes TEXT NOT NULL DEFAULT '',
    supervisor_feedback TEXT NOT NULL DEFAULT '',
    requested_revisions_json TEXT NOT NULL DEFAULT '[]',
    decision_ids_json TEXT NOT NULL DEFAULT '[]',
    action_items_json TEXT NOT NULL DEFAULT '[]',
    evidence_refs_json TEXT NOT NULL DEFAULT '[]',
    current_revision INTEGER NOT NULL DEFAULT 1,
    created_by TEXT NOT NULL,
    updated_by TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS meeting_revisions (
    id TEXT PRIMARY KEY,
    meeting_id TEXT NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    revision_number INTEGER NOT NULL,
    content_json TEXT NOT NULL,
    contributor_id TEXT NOT NULL,
    change_summary TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    UNIQUE(meeting_id, revision_number)
);

-- =====================================================================
-- 8. Unified SQLite FTS5 Search Index
-- =====================================================================
CREATE VIRTUAL TABLE IF NOT EXISTS search_index USING fts5(
    entity_type,
    entity_id,
    title,
    subtitle,
    body,
    tokenize='porter unicode61'
);
