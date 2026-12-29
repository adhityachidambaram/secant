# Slice 2: the new look and the 3D core

28 December 2026. Patch 0002 in `secant-platform-slice2.zip`, on top of slice 1. Not merged, not pushed.

## What works now

- **One palette, dark and light:** turquoise, coral, orange, mint, ice, pink, a little lavender. Red, amber and green keep their meaning.
- **A folded-paper shape for every page**, glass panels with one folded corner, a faceted ground.
- **3D core on the Command Center:** the connected projects and the main pages stand around it as islands. Each shows its real state and is a link. It can be turned with the mouse, and turns faster while an investigation runs.
- **Still picture instead of 3D** where the browser has no WebGL 2, or somebody asked their computer for less movement. On a phone only the core is shown.

## Files

- **Created in `frontend/src/`:** `lib/lowpoly.ts`, `lib/universe.ts`, `lib/backdrop.ts`, `lib/three-shape.ts`, `components/scene/` (six files), `lib/look.test.ts`, `lib/scene.test.ts`.
- **Changed:** colours and styles, the head of every page, sign-in, menu, top bar, the switch control, `frontend/package.json` and its lock file, docs, `web/`.
- **Not touched:** the engine, the service, the database, the API.

## Packages (your yes of 28 December)

| Package | Version | Licence |
|---|---|---|
| three | 0.188.0 | MIT |
| @react-three/fiber | 9.8.2 | MIT |
| motion | 15.0.3 | MIT |
| @types/three (building only) | 0.188.0 | MIT |

They bring small helpers of their own. The licence texts of all that is shipped are in `web/licences.txt`. npm reported no known weakness on 28 December.

## Tests, with what came out

| Check | Result |
|---|---|
| All Python tests | 851 passed, 0 failed |
| Console tests | 35 passed (19 before) |
| Contrast of 8 text colours on 4 surfaces, dark and light | all 4.5 or more |
| The 3D scene, built and moved without a graphics card | every label stays under its island |
| Type check, code style, build | clean |
| A look in a browser, `npm run e2e` | **not done**: no browser can be started where this was built |

## Limits

- The 3D code is 0.9 MB. It loads after the page, from the same server.
- Whether 3D runs smoothly on an old laptop has not been measured.
- The islands show projects and pages. Servers follow with the live signals.

## Next

Live signals: new tables, a small collector, charts, and a signal that becomes an incident.
