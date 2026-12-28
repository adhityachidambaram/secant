# Live readings of servers

How to start: [setup](setup.md). A signal says that something is unusual. It names no cause and starts nothing.

## Four ways to notice

| Way | When |
|---|---|
| Limit | Three minutes above the level where things break, such as a disk at 95% |
| Usual range | It left the range of the last six hours, by enough to matter, for three minutes. Or it more than doubled or halved |
| Steady growth | Memory or a disk grew for two hours without a pause and would be full within a day |
| Silence | No reading for two minutes |

- **Time of day:** what has looked the same around this hour on three earlier days is no news.
- **While a signal is open** it is compared with the time before it. After a day the new level counts as usual.
- **Severity:** a limit or silence is high, the usual range medium, growth low. Three measures at once are high.

## From a signal to an incident

1. **Investigate** writes the readings of the server, and of those it needs or that need it, into files.
2. The same engine that reads handed-in files investigates them.
3. It needs 40 minutes of readings from before the signal. Otherwise it refuses.
4. Readings alone never prove a cause, so the answer is at most a likely one.

## How well it notices

Measured on made-up servers: busy days, quiet nights, noise, short spikes, and a backup every night. The rules were set on other seeds than this one. A first try on seed 20270311 missed 3 of 60 full processors; the limit then went from 97% to 95%, and everything was measured anew.

<!-- measured healthy -->

| Signals a day on one healthy server | First 3 days | After that |
| --- | --- | --- |
| A limit of 90% | 0.0 | 0.0 |
| Three times the spread | 28.8 | 29.27 |
| Secant | 5.29 | 0.47 |

<!-- end -->

<!-- measured faults -->

| Fault | Looked for | A limit of 90% | Three times the spread | Secant |
| --- | --- | --- | --- | --- |
| A process takes the whole processor | 1 hour | 60 of 60, after 4 minutes | 60 of 60, after 2 minutes | 60 of 60, after 4 minutes |
| Processor use up by 15 points | 1 hour | 0 of 60 | 31 of 60, after 4 minutes | 16 of 60, after 16 minutes |
| Answers take four times as long | 1 hour | 0 of 60 | 60 of 60, after 2 minutes | 60 of 60, after 4 minutes |
| Answers take one and a half times as long | 1 hour | 0 of 60 | 29 of 60, after 10 minutes | 3 of 60, after 18 minutes |
| Incoming traffic stops | 1 hour | 0 of 60 | 17 of 60, after 4 minutes | 35 of 60, after 4 minutes |
| Memory leaks, 5 points an hour | 6 hours | 6 of 60, after 314 minutes | 60 of 60, after 26 minutes | 60 of 60, after 86 minutes |
| A disk fills up, 2 points an hour | 6 hours | 0 of 60 | 60 of 60, after 4 minutes | 60 of 60, after 94 minutes |

<!-- end -->

- **The first three days are noisy.** Nobody knows yet that every morning and every backup looks like this.
- **Missed on purpose:** a processor 15 points busier, or answers half as slow again. Few people want to be called for that.
- **Traffic that stops at night** is missed when there was little of it anyway.
- **Growth takes over an hour** to be sure of.
- **Not measured:** real servers over days, and people's opinion of the signals.

Again: `python -m bench.signals --seed 20270418 --servers 60`, then `python -m bench.signals --write`

## How many servers one service carries

Every server sends its 13 measures every 10 seconds, five people have the pages open, and one incident is investigated meanwhile. Nothing was refused.

<!-- measured load -->

| Servers | Readings a second | A collector waits | A page waits | Investigation meanwhile | Processor | Memory |
|---|---|---|---|---|---|---|
| 5 | 6 | 7 ms, 95 in 100 under 9, slowest 12 | 6 ms, 95 in 100 under 17, slowest 78 | 3.2 s | 18% of one core | 124 MB |
| 20 | 26 | 8 ms, 95 in 100 under 11, slowest 15 | 5 ms, 95 in 100 under 20, slowest 196 | 3.3 s | 27% of one core | 133 MB |
| 50 | 65 | 8 ms, 95 in 100 under 31, slowest 1,343 | 6 ms, 95 in 100 under 82, slowest 651 | 3.7 s | 60% of one core | 152 MB |

<!-- end -->

Then the service was killed without a warning and started again, and every collector sent its last five minutes in the same moment:

<!-- measured load-killed -->

| Servers | Answers again after | Readings it had said were safe | Everybody catches up at once |
|---|---|---|---|
| 5 | 0.7 s | 5 of 5 still there | 1,950 of 1,950 readings in 0.1 s |
| 20 | 0.7 s | 20 of 20 still there | 7,800 of 7,800 readings in 0.2 s |
| 50 | 0.9 s | 50 of 50 still there | 19,500 of 19,500 readings in 0.7 s |

<!-- end -->

- **On one computer:** the service, the servers it was sent readings by and the people all ran on the same 4 cores. Over a real network it takes longer.
- **A day of readings** was there at the start. The questions the pages ask don't get slower with more days: they go straight to one server and one measure.
- **A power cut** wasn't tried. It can cost the last moments before it, a killed program can't.
- **Not measured:** more than 50 servers, and more than a few minutes.

Again: `python -m bench.load`, then `python -m bench.load --write`
