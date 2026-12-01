CREATE TABLE experiment_proposals (
    experiment_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    content_json TEXT NOT NULL,
    lifecycle_state TEXT NOT NULL DEFAULT 'proposed',
    current_revision INTEGER NOT NULL DEFAULT 1,
    created_by TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_by TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE experiment_proposal_revisions (
    experiment_id TEXT NOT NULL REFERENCES experiment_proposals(experiment_id),
    revision_number INTEGER NOT NULL,
    content_json TEXT NOT NULL,
    lifecycle_state TEXT NOT NULL,
    contributor_id TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    change_summary TEXT NOT NULL,
    PRIMARY KEY (experiment_id, revision_number)
);
