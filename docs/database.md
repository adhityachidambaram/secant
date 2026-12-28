# Database

One SQLite file, `SECANT_DATA/secant.db`, and beside it `readings.db` for the readings of servers (see below). Its shape comes only from `service/migrations/`, applied in order, each once, in a transaction.

**Why SQLite:** one team, one service, a few writes a minute. It needs no server, backs up as one file, and has the two things an approval needs: transactions and rules the database enforces itself.

## Tables

```mermaid
erDiagram
  users ||--o{ sessions : has
  users ||--o{ reviews : starts
  users ||--o{ decisions : makes
  projects ||--o{ runs : "is checked by"
  projects ||--o{ incidents : has
  runs ||--o{ events : reports
  runs ||--o| verifications : "ends in"
  incidents ||--o{ packages : "has versions"
  packages ||--o{ reviews : "is read in"
  packages ||--o| decisions : "gets one"
  reviews ||--o{ opened : records
  assets ||--o{ collector_keys : has
  incidents ||--|| incident_numbers : has
  incidents ||--o{ assignments : "is given in"
  incidents ||--o{ comments : has
  incidents ||--o{ incident_links : "belongs to others by"
  users ||--o{ notifications : gets
  assets ||--o{ asset_links : needs
  assets ||--o{ signals : "is noticed in"
  runs |o--o| signals : "looks into"
```

| Table | One row is | Rules the database enforces |
|---|---|---|
| `users` | A person with a role | Name unique whatever its case; one of four roles |
| `sessions` | A signed-in browser | Only the hash of the token is kept |
| `login_failures` | A failed try | Used to slow down guessing |
| `projects` | A `secant.yaml` Secant may read | Name unique |
| `runs` | A check, or a check after a fix | One active run per project |
| `events` | One step of a run | Numbered, so a page can go on after a break |
| `incidents` | One bad day of one project | One per project and day |
| `packages` | One version of the answer: package, evidence, trace, drawing data | **Never changed, never deleted** (triggers) |
| `reviews` | A one-time ticket: person, incident, version, end time | Only its hash is kept |
| `opened` | "This evidence was opened in this review" | Once per piece |
| `decisions` | Approve, reject or send back, with a reason | One per version; reason not empty; **never changed, never deleted** |
| `verifications` | Result of the checks after a fix | Fixed, not fixed, or can't tell |
| `audit` | Who did what | **Append-only**; each line sealed with the line before it |
| `assets` | A watched server | Name unique whatever its case, also after it is gone |
| `asset_links` | "This server needs that one" | Never to itself |
| `collector_keys` | A key of a collector | Only its hash is kept; at most one in use per server |
| `signals` | Something unusual about a server, from when to when, and the run it led to | One open per server and measure |
| `incident_numbers` | INC, a year and a count for one incident | One per incident, no number twice; **never changed** |
| `assignments` | "This incident now belongs to" somebody or nobody | **Append-only**; the newest line counts |
| `comments` | What a person wrote about an incident | Not empty; **never changed, never deleted** |
| `incident_links` | Two incidents that belong together, says a person | Never to itself; one per pair |
| `notifications` | A note for one person | The newest 200 are kept |
| `knowledge` | A playbook or a decided incident, as searchable text | FTS5, ranked by BM25 |

All tables are `STRICT`, so a column holds only its own type. Foreign keys are on.

## How it is used

- **WAL mode:** pages keep reading while a run writes.
- **Writes are short transactions.** The investigation itself runs outside of them.
- **A new check of the same day** adds a version. The old one stays readable, and an approval belongs to one version only.
- **After a crash:** a run that was cut off is closed as failed when the service starts again. Runs that only waited are taken up.

## Readings of servers

`readings.db` holds numbers only: `raw` for 7 days, `hourly` for 90. They come every few seconds, so they have a file of their own: writing them never keeps an approval waiting, and losing them loses no decision.

## The audit chain

- Each line holds `HMAC-SHA256(key, line + seal of the line before)`.
- The key is in `audit.key`, beside the database and not in it. Somebody who can only edit the database can't rewrite history unnoticed.
- Check it: `python -m service check-audit`, or the audit page.
- **Not covered:** lines cut off at the very end, and somebody who has the key as well. Ship the log to another machine if that matters.

## Backup

```bash
sqlite3 data/secant.db ".backup 'secant-backup.db'"
```

Keep `audit.key` too, and keep it somewhere else. The evidence folders in `data/` can be made again from the project as long as the project still has those days. Files that people handed in (`data/handed_in/`) can't be made again: copy them too.

## Changing the schema

1. Add `service/migrations/<next number>_<what>.sql`. Never edit one that has been released.
2. Run `python -m pytest tests/test_service.py -q`.
3. `GET /api/health` shows the version in use.

When a new version meets a database in use, it is first copied whole, checked and kept as `secant-before-<number>.db`. If the copy fails, nothing is changed and the service doesn't start. To go back: stop the service, put the copy in place of `secant.db`, delete `secant.db-wal` and `secant.db-shm`, start the older version.
