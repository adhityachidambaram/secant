-- Servers that send readings, and what was unusual about them. The readings themselves are in a file of their own, readings.db.
CREATE TABLE assets (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL COLLATE NOCASE UNIQUE,
  kind TEXT NOT NULL CHECK (kind IN ('server', 'virtual machine', 'container', 'database', 'other')),
  note TEXT NOT NULL,
  added_by INTEGER REFERENCES users (id),
  added_at TEXT NOT NULL,
  retired_at TEXT
) STRICT;

CREATE TABLE asset_links (
  asset_id INTEGER NOT NULL REFERENCES assets (id),
  uses_id INTEGER NOT NULL REFERENCES assets (id),
  PRIMARY KEY (asset_id, uses_id),
  CHECK (asset_id <> uses_id)
) STRICT;

CREATE TABLE collector_keys (
  id INTEGER PRIMARY KEY,
  asset_id INTEGER NOT NULL REFERENCES assets (id),
  key_hash TEXT NOT NULL UNIQUE,
  made_at TEXT NOT NULL,
  revoked_at TEXT
) STRICT;
CREATE UNIQUE INDEX one_key_per_asset ON collector_keys (asset_id) WHERE revoked_at IS NULL;

CREATE TABLE signals (
  id INTEGER PRIMARY KEY,
  asset_id INTEGER NOT NULL REFERENCES assets (id),
  measure TEXT NOT NULL,
  method TEXT NOT NULL CHECK (method IN ('limit', 'usual range', 'steady growth', 'silence')),
  severity TEXT NOT NULL CHECK (severity IN ('HIGH', 'MEDIUM', 'LOW')),
  text TEXT NOT NULL,
  value REAL,
  usual REAL,
  together TEXT NOT NULL,
  opened_at TEXT NOT NULL,
  last_at TEXT NOT NULL,
  closed_at TEXT,
  run_id INTEGER REFERENCES runs (id)
) STRICT;
CREATE UNIQUE INDEX one_open_signal ON signals (asset_id, measure) WHERE closed_at IS NULL;
CREATE INDEX signals_by_time ON signals (opened_at);
