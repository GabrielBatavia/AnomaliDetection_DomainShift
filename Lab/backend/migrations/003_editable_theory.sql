ALTER TABLE theory_concepts ADD COLUMN current_revision INTEGER NOT NULL DEFAULT 1;
ALTER TABLE theory_concepts ADD COLUMN human_edited INTEGER NOT NULL DEFAULT 0;
CREATE TABLE IF NOT EXISTS theory_revisions (
    id TEXT PRIMARY KEY,
    concept_id TEXT NOT NULL,
    revision_number INTEGER NOT NULL,
    content_json TEXT NOT NULL,
    contributor_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE(concept_id, revision_number)
);
