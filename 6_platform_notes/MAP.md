# The infrastructure map

28 December 2026. Patch 0006 in `secant-platform-map.zip`, on top of the slices before. Not merged, not pushed.
(In the plan this is slice 5.)

## What works now

- **A 3D map of the watched servers.** Each kind has its own paper house. The colour of its ground shows its real state, and the words beside it say the same.
- **Who needs whom:** arrows between the servers. Admins add and take off connections right there, with an undo.
- **If it fails:** choose a server and see every other one a fault there can reach.
- **Turn it, move closer, filter** by kind and state. Choose a server for its newest readings, open signals and the Investigate button.
- **Go back in time**, up to one day: the state then, from the signals that were kept.
- **Without 3D** there is a still picture, and always a list with the same facts. The names are buttons, so a keyboard is enough.
- **Six made-up servers in the demo** (`python -m demo.web`), marked as made up, with buttons to break one. What Secant notices and answers about them is real.

## Files

- **Created:** `demo/servers.py`, in `frontend/src/`: `pages/map.tsx`, `lib/map.ts` and its test, `components/map/` (three files), `components/signals/sample-servers.tsx`.
- **Changed:** `demo/web.py`, menu, Signal Observatory, shapes, docs, `web/`.
- **Not touched:** the engine, the database, the API of the service. The demo has one more route of its own.

## Tests, with what came out

| Check | Result |
|---|---|
| All Python tests, on your team's main f62ff8f | 916 passed, 0 failed (915 before) |
| Console tests | 52 passed (46 before) |
| The 3D scene, built and turned without a graphics card | every name stays under its house; choosing one marks what a fault can reach |
| The demo, run for real | "The orders database slows down" pressed; three minutes later 6 signals on 5 servers; Investigate on `web-1` named `orders-db`, likely cause, medium confidence |
| Type check, code style, build | clean |
| A look in a browser, `npm run e2e` | **not done**: no browser can be started where this was built. `secant-map.png` is drawn from the app's own shapes, not a screenshot |

## Limits

- **Connections are entered by people.** The map finds none by itself.
- **Kinds:** server, virtual machine, container, database, other. Load balancers, queues and cloud services count as other for now.
- **The past** knows which signals were open, not every reading. The connections are always those of today.
- **At most 36 servers are drawn**, those with open signals first. The list has all.
- The part of a fault that is not watched is not on the map.

## Next, each needs your yes first

- More connectors, such as Prometheus or PostgreSQL: they need new packages.
- Organisations and sign-up: new tables of step 3, and a mail account.
- The collector on one of your team's machines.
