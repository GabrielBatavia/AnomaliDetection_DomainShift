CREATE TABLE IF NOT EXISTS proposed_claims (
    claim_id TEXT PRIMARY KEY,
    statement TEXT NOT NULL,
    evidence TEXT NOT NULL,
    limitations TEXT NOT NULL,
    proposed_by TEXT NOT NULL,
    session_id TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'proposed',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS session_tasks (
    session_id TEXT NOT NULL,
    task_id TEXT NOT NULL,
    title TEXT NOT NULL,
    status TEXT NOT NULL,
    notes TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY(session_id, task_id)
);

CREATE INDEX IF NOT EXISTS idx_events_producer_sequence ON events(session_id, producer_id, sequence);
