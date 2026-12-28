-- The incident desk: who looks after an incident, what people say about it, and what belongs together. Nothing that was there is changed.

CREATE TABLE incident_numbers (
  incident_id TEXT PRIMARY KEY REFERENCES incidents (id),
  year INTEGER NOT NULL,
  n INTEGER NOT NULL CHECK (n > 0),
  UNIQUE (year, n)
) STRICT;

-- every hand-over is a new line; the newest one counts, and nobody (user_id is null) is an answer too
CREATE TABLE assignments (
  id INTEGER PRIMARY KEY,
  incident_id TEXT NOT NULL REFERENCES incidents (id),
  user_id INTEGER REFERENCES users (id),
  by_user INTEGER NOT NULL REFERENCES users (id),
  at TEXT NOT NULL
) STRICT;
CREATE INDEX assignments_of ON assignments (incident_id, id);

CREATE TABLE comments (
  id INTEGER PRIMARY KEY,
  incident_id TEXT NOT NULL REFERENCES incidents (id),
  version INTEGER NOT NULL,
  user_id INTEGER NOT NULL REFERENCES users (id),
  text TEXT NOT NULL CHECK (length(trim(text)) > 0),
  at TEXT NOT NULL
) STRICT;
CREATE INDEX comments_of ON comments (incident_id, id);

CREATE TABLE incident_links (
  id INTEGER PRIMARY KEY,
  incident_id TEXT NOT NULL REFERENCES incidents (id),
  other_id TEXT NOT NULL REFERENCES incidents (id),
  kind TEXT NOT NULL CHECK (kind IN ('same cause', 'came from', 'related')),
  by_user INTEGER NOT NULL REFERENCES users (id),
  at TEXT NOT NULL,
  removed_at TEXT,
  CHECK (incident_id <> other_id)
) STRICT;
CREATE UNIQUE INDEX one_link_per_pair ON incident_links (min(incident_id, other_id), max(incident_id, other_id)) WHERE removed_at IS NULL;

CREATE TABLE notifications (
  id INTEGER PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES users (id),
  incident_id TEXT NOT NULL REFERENCES incidents (id),
  text TEXT NOT NULL,
  at TEXT NOT NULL,
  read_at TEXT
) STRICT;
CREATE INDEX notifications_of ON notifications (user_id, id);

INSERT INTO incident_numbers (incident_id, year, n)
  SELECT id, CAST(substr(opened_at, 1, 4) AS INTEGER), ROW_NUMBER() OVER (PARTITION BY substr(opened_at, 1, 4) ORDER BY opened_at, id) FROM incidents;

CREATE TRIGGER comments_stay BEFORE UPDATE ON comments BEGIN SELECT RAISE(ABORT, 'a comment is never changed'); END;
CREATE TRIGGER comments_last BEFORE DELETE ON comments BEGIN SELECT RAISE(ABORT, 'a comment is never deleted'); END;
CREATE TRIGGER numbers_stay BEFORE UPDATE ON incident_numbers BEGIN SELECT RAISE(ABORT, 'an incident keeps its number'); END;
CREATE TRIGGER assignments_stay BEFORE UPDATE ON assignments BEGIN SELECT RAISE(ABORT, 'a hand-over is never changed'); END;
CREATE TRIGGER assignments_last BEFORE DELETE ON assignments BEGIN SELECT RAISE(ABORT, 'a hand-over is never deleted'); END;
