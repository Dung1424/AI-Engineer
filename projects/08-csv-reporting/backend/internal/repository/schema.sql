CREATE TABLE IF NOT EXISTS schema_versions(version INTEGER PRIMARY KEY);
INSERT OR IGNORE INTO schema_versions VALUES(1);
CREATE TABLE IF NOT EXISTS datasets(
 id TEXT PRIMARY KEY, owner TEXT NOT NULL, hash TEXT NOT NULL,
 title TEXT NOT NULL, row_count INTEGER NOT NULL, created_at TEXT NOT NULL, payload TEXT NOT NULL,
 UNIQUE(owner,hash)
);
CREATE INDEX IF NOT EXISTS ix_datasets_owner ON datasets(owner);
CREATE TABLE IF NOT EXISTS analyses(
 id TEXT PRIMARY KEY, dataset_id TEXT NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
 query_hash TEXT NOT NULL, payload TEXT NOT NULL, created_at TEXT NOT NULL,
 UNIQUE(dataset_id,query_hash)
);
CREATE TABLE IF NOT EXISTS notes(
 id TEXT PRIMARY KEY, analysis_id TEXT NOT NULL REFERENCES analyses(id) ON DELETE CASCADE,
 request_id TEXT NOT NULL, provider TEXT NOT NULL, status TEXT NOT NULL,
 payload TEXT NOT NULL, created_at TEXT NOT NULL,
 UNIQUE(analysis_id,request_id)
);
CREATE UNIQUE INDEX IF NOT EXISTS ix_active_note ON notes(analysis_id) WHERE status IN ('queued','running');
CREATE TABLE IF NOT EXISTS ai_text_cache(
 cache_key TEXT PRIMARY KEY, label TEXT NOT NULL, model TEXT NOT NULL, created_at TEXT NOT NULL
);
