CREATE TABLE users (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL UNIQUE COLLATE NOCASE CHECK (length(name) BETWEEN 2 AND 60),
  role TEXT NOT NULL CHECK (role IN ('viewer', 'investigator', 'approver', 'admin')),
  password TEXT NOT NULL,
  active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
  created_at TEXT NOT NULL
) STRICT;

CREATE TABLE sessions (
  token_hash TEXT PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  csrf TEXT NOT NULL,
  expires_at TEXT NOT NULL
) STRICT;

CREATE TABLE login_failures (name TEXT NOT NULL COLLATE NOCASE, address TEXT NOT NULL, at TEXT NOT NULL) STRICT;
CREATE INDEX login_failures_by_time ON login_failures (at);

CREATE TABLE projects (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL UNIQUE,
  file TEXT NOT NULL,
  added_by INTEGER REFERENCES users (id),
  added_at TEXT NOT NULL
) STRICT;

CREATE TABLE incidents (
  id TEXT PRIMARY KEY,
  project_id INTEGER NOT NULL REFERENCES projects (id),
  day TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('waiting', 'approved', 'rejected', 'sent_back', 'fixed', 'not_fixed')),
  version INTEGER NOT NULL,
  headline TEXT NOT NULL,
  severity TEXT NOT NULL,
  band TEXT NOT NULL,
  verdict TEXT NOT NULL,
  root TEXT,
  opened_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  UNIQUE (project_id, day)
) STRICT;

CREATE TABLE runs (
  id INTEGER PRIMARY KEY,
  kind TEXT NOT NULL CHECK (kind IN ('check', 'verify')),
  project_id INTEGER NOT NULL REFERENCES projects (id),
  incident_id TEXT REFERENCES incidents (id),
  day TEXT,
  state TEXT NOT NULL DEFAULT 'queued' CHECK (state IN ('queued', 'running', 'quiet', 'incident', 'verified', 'failed')),
  message TEXT,
  started_by INTEGER REFERENCES users (id),
  created_at TEXT NOT NULL,
  finished_at TEXT
) STRICT;
CREATE UNIQUE INDEX one_run_per_project ON runs (project_id) WHERE state IN ('queued', 'running');

CREATE TABLE events (
  id INTEGER PRIMARY KEY,
  run_id INTEGER NOT NULL REFERENCES runs (id),
  at TEXT NOT NULL,
  stage TEXT NOT NULL,
  detail TEXT NOT NULL
) STRICT;
CREATE INDEX events_by_run ON events (run_id, id);

CREATE TABLE packages (
  incident_id TEXT NOT NULL REFERENCES incidents (id),
  version INTEGER NOT NULL,
  run_id INTEGER NOT NULL REFERENCES runs (id),
  plan_hash TEXT NOT NULL,
  package TEXT NOT NULL,
  evidence TEXT NOT NULL,
  trace TEXT NOT NULL,
  picture TEXT NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY (incident_id, version)
) STRICT;

CREATE TABLE reviews (
  ticket_hash TEXT PRIMARY KEY,
  incident_id TEXT NOT NULL,
  version INTEGER NOT NULL,
  user_id INTEGER NOT NULL REFERENCES users (id),
  expires_at TEXT NOT NULL,
  used_at TEXT,
  FOREIGN KEY (incident_id, version) REFERENCES packages (incident_id, version)
) STRICT;

CREATE TABLE opened (
  ticket_hash TEXT NOT NULL REFERENCES reviews (ticket_hash),
  evidence_id TEXT NOT NULL,
  at TEXT NOT NULL,
  PRIMARY KEY (ticket_hash, evidence_id)
) STRICT;

CREATE TABLE decisions (
  id INTEGER PRIMARY KEY,
  incident_id TEXT NOT NULL,
  version INTEGER NOT NULL,
  user_id INTEGER NOT NULL REFERENCES users (id),
  decision TEXT NOT NULL CHECK (decision IN ('approve', 'reject', 'send_back')),
  reason TEXT NOT NULL CHECK (length(trim(reason)) > 0),
  plan_hash TEXT NOT NULL,
  at TEXT NOT NULL,
  UNIQUE (incident_id, version),
  FOREIGN KEY (incident_id, version) REFERENCES packages (incident_id, version)
) STRICT;

CREATE TABLE verifications (
  run_id INTEGER PRIMARY KEY REFERENCES runs (id),
  incident_id TEXT NOT NULL REFERENCES incidents (id),
  status TEXT NOT NULL CHECK (status IN ('FIXED', 'NOT_FIXED', 'CANNOT_TELL')),
  report TEXT NOT NULL,
  at TEXT NOT NULL
) STRICT;

CREATE TABLE audit (
  id INTEGER PRIMARY KEY,
  at TEXT NOT NULL,
  actor TEXT NOT NULL,
  action TEXT NOT NULL,
  object TEXT NOT NULL,
  detail TEXT NOT NULL,
  previous TEXT NOT NULL,
  seal TEXT NOT NULL
) STRICT;

-- what was read, decided and logged can be added to and never rewritten
CREATE TRIGGER packages_stay BEFORE UPDATE ON packages BEGIN SELECT RAISE(ABORT, 'a stored package is never changed'); END;
CREATE TRIGGER packages_remain BEFORE DELETE ON packages BEGIN SELECT RAISE(ABORT, 'a stored package is never deleted'); END;
CREATE TRIGGER decisions_stay BEFORE UPDATE ON decisions BEGIN SELECT RAISE(ABORT, 'a decision is never changed'); END;
CREATE TRIGGER decisions_remain BEFORE DELETE ON decisions BEGIN SELECT RAISE(ABORT, 'a decision is never deleted'); END;
CREATE TRIGGER audit_stays BEFORE UPDATE ON audit BEGIN SELECT RAISE(ABORT, 'the audit log is append-only'); END;
CREATE TRIGGER audit_remains BEFORE DELETE ON audit BEGIN SELECT RAISE(ABORT, 'the audit log is append-only'); END;

CREATE VIRTUAL TABLE knowledge USING fts5 (title, body, kind UNINDEXED, link UNINDEXED, tokenize = 'porter unicode61');
