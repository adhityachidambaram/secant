# Five dashboards, and what else is new

28 December 2026. Two patches after the map, on the team's main f62ff8f.

## The five dashboards

| Dashboard | Tabs, in this order |
|---|---|
| Command Center | none |
| Monitoring | Server map, Live signals, Connections |
| Investigations | Hand in, All incidents, One incident (War Room, Breakdown, Causal graph, Evidence, Replay) |
| Fix and Approve | Repair plans, Approvals |
| Proof and Admin | Benchmarks, Playbooks, People, Audit log |

- **Names and order** are those of the layouts Priya designs on.
- **Old addresses** still work: each opens the right tab.
- **Who sees what** is as before: People and Audit log only for an admin, Hand in only for those who may start an investigation.
- **Connections is new.** Servers and data projects are added and changed there. The same buttons are gone from three other places.
- **The look is unchanged.** It waits for Priya's design. Menu and tabs are one list in `frontend/src/app/nav.ts`, apart from how they are drawn.

## Also new

- **Audit log:** search by words, person, kind and day. A changed line is reported whatever the search leaves out.
- **Causal graph:** a slider steps through every moment the evidence gives a time for.
- **Screenshots of everything:** one command, see README.txt.

## Tested

- **934 Python tests and 63 page tests pass** on f62ff8f with these patches.

- **Every page is drawn** with the answers of a running service in a test, without a browser. A page that breaks is found. One that only looks wrong isn't.
- **Load:** 50 made-up servers, five readers and an investigation at once on 4 cores. Nothing was refused; half of the pages came within 6 ms, the slowest took 0.7 s.
- **Killed and started again:** back in under a second, and nothing it had said was safe was missing.

## Found and fixed

- Asking for the newest readings got slower with every day of data: 189 ms with five servers after a week, now 1 ms.
- A number that is too large in an address made the service answer with an error of its own. It is now refused in plain words.

## Limits

- **Nobody has seen the pages in a browser yet.** The screenshot command and the browser walk are written for the new menu but were not run: no browser can be started where this is built. The preparation of the screenshots was tried without one: a broken server and night were noticed after about two minutes.
- Not measured: more than 50 servers, more than a few minutes, a power cut.
- No new package, no new table, no change to the engine.
