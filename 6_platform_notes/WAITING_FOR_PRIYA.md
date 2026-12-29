# Waiting for Priya

| # | What | Why it needs a yes | Blocks |
|---|---|---|---|
| 1 | Packages A: `three`, `@react-three/fiber`, `@types/three`, `motion` | Outside Secant's own list | Slice 2, 5 (**yes, 28 December**) |
| 2 | Database step 2: new tables added to SQLite, none changed | The brief wants the plan reviewed first | Slice 3, 4 (**yes, 28 December**) |
| 3 | A small read-only collector on one Linux server or laptop of the team | It runs on somebody's machine | The live part of slice 4. Tests run on the cloud computer |
| 4 | Merging any zip into the team's main | Standing rule: no push | Nothing |
| 5 | Somebody of the team opens the new pages once in a browser: Intake, Decomposition, Command Center, Signal Observatory, Replay Lab, Benchmark Lab | No browser can be started where the code is built | Calling the slices verified |

Packages B and C, a mail account and PostgreSQL are asked for only when their slice comes up.

Asked on 28 December, about 05:10 UTC: what to build next.

| # | Choice | What the yes covers |
|---|---|---|
| 6 | Repair what a look at the pages in a browser finds | Nothing new; `npm run pictures` in `frontend/` takes screenshots of everything in one go |
| 7 | Sign-up and organisations | Database step 3: new tables and an `organization_id` on every top table. Email needs a mail account |
| 8 | More connections, such as Prometheus and PostgreSQL | Packages B, and a server to test on |
| 9 | Priya's own design for the five dashboards | Priya said on 28 December: "i will design it with my own plan". No restyling until it comes |
