# Opening a version

In your own copy of the team's `secant` folder, put the full path of the file in place of PATH:

```
git fetch origin
git fetch PATH/secant-round10c.bundle "refs/heads/*:refs/heads/claude/*"
git switch claude/secant-round10c
```

Fetching adds branches and changes none of yours. All of these sit on main 600cdb97.

| File | Branch | What it is |
|---|---|---|
| secant-round10c.bundle | `claude/secant-round10c` | The newest. Wait for the examiner's mark before you push it |
| secant-round10.bundle | `claude/secant-round10` | Marked 68.5. Don't push: calls a day loaded twice fine |
| secant-round11.bundle, .zip | `claude/secant-round11` | Marked 65.3. Don't push |
| secant-round12.bundle, .zip | `claude/secant-round12` | Lower than round 10 on real outages. Don't push |
| secant-readme.bundle | `claude/secant-readme` | Main with only the README updated |
| secant-new-versions.bundle | `claude/readme`, `claude/round9`, `claude/round10-gapfixer` | The versions of last night |
| round10-unfinished/ | `claude/round10b` | Round 10 as saved at 1:30 AM |
| secant-versions.bundle | `claude/round6`, `round7`, `round8-unfinished`, `round6-with-platform` | The older versions |

- CURRENT.md is the builder's own list of versions and checks.
- The `.patch` files hold the code changes without test recordings, for reading.
