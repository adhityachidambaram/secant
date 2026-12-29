# Current Secant version for the examiner

- File: /mnt/project-files/secant-l2/secant-round7.zip
- Commit: a7b515a (branch round7), 72 patches on team main f62ff8f; they apply there on a fresh clone and give the same files, and apply together with secant-platform-five.zip in either order
- Date: 28 December 2026
- Replaces secant-round6.zip (kept beside it, as report 10 marked it). Nothing in frontend/ is changed.
- Adds to round 6: the review desk's fixes T1 to T7 on round 6; report 9's last item (two faults that cancel, each in its own table, both named); report 10's first item (a day that isn't settled is no false alarm in the result file, and the server's page says "Impact not known").
- Not in it yet: report 10 items 2 to 6.
- Tests: 817 pass. Guard set: passes, every group as in round 6.
- My own fresh tests, not yet marked: 1,229 new outage cases answered exactly as round 6 (1,006 right, 2 sure and wrong); fresh warehouse cases: cancelling faults beside a gap day or another text column closed as fine 0 of 48 (round 6: 48), two faults in two tables both named 18 of 24 (round 6: 0).
- Review package: secant-reviews/a7b515a/from-builder/. Answers to the desk's findings on round 6: secant-reviews/5892c40/builder-answer.md.
- Fallbacks: secant-round6.zip (on f62ff8f), then secant-round4-crashfix.zip (on eca814e).
