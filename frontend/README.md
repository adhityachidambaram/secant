# The console

The source of what Secant shows in the browser: a command center with a War Room, an intake for files, a decomposition of the evidence, a causal graph, an evidence explorer, a replay lab, remediation, approvals and a benchmark lab. The built pages are in `../web`, and the service serves them as they are. Changing them needs Node 22.18 or newer.

```bash
npm ci
npm run dev          # http://localhost:5173, asks the demonstration on port 8470 (start it with: python -m demo.web); SECANT_URL names another service
npm test             # the functions that decide what a page says
npm run build        # checks the types and writes ../web
npm run e2e          # a browser walks through every page against a real service; PYTHON and BROWSER name what to use
```

| Folder | Holds |
|---|---|
| `src/services` | Every request to the API. `tests/test_web.py` compares them with the API itself |
| `src/types` | What the API sends, compared with the Python models by the same test |
| `src/hooks`, `src/stores` | Asking again, following a run, reviews, and what the console remembers |
| `src/lib` | What a page says: words, stages, experiments, graph. Plain functions without React |
| `src/components` | Parts, by page; `ui` holds the controls |
| `src/pages`, `src/app` | The pages, their addresses, menu and sign-in |
| `e2e` | The walk through the console |

Rules: nothing is drawn that the API did not send, text from the platform is only ever put in as text, and nothing is loaded from outside. Cyan is what the platform reported, violet what Secant worked out on its copy, green agrees with the ledger or was checked, amber waits for a person, red is a critical incident or the place where a fault entered.
