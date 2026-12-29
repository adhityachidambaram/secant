# Round 2: what may be learned from, what is kept aside, and what counts as a win

Written on 28 December 2026, 10:55 IST, before any training of round 2 and before either new real set was unpacked. Fixed base: **round 5, commit 35c16ef**. The engine may change meanwhile; this round doesn't follow it.

## Aim

What `README.md` of round 1 found missing: a service that goes quiet or comes back too small while its callers carry on, a lookup service that gets busy as a bystander, a database only its caller sees, throttling, and healthy systems when a tenth of the evidence is left.

## Sources new in this round

| Source | Outages | Licence | Made by | Use |
|---|--:|---|---|---|
| TeaStore (Zenodo 23787391), opened in round 1 | 41, and 41 quiet stretches | CC BY 4.0 | others | choosing; the last fit learns from it too |
| Round 1's final recordings, opened | 184 and 32 healthy | the project's own | recorded here | choosing; the last fit learns from them too |
| New practice recordings (`live2.py`, seeds 60001 on) | about 120 | the project's own | recorded here | learning |
| New drawn outages (`simulate.py`, seeds from 200,000) | as many as useful | the project's own | drawn by a program | learning only |
| **PetShop** (amazon-science/petshop-root-cause-analysis) | 68, and stretches without a fault | CC BY 4.0 | Amazon | **kept aside, opened once** |
| **AnoMod, Social Network part** (Zenodo 18342898) | about 12 | CC BY 4.0 | others | **kept aside, opened once** |
| AnoMod, Train Ticket part | about 12 | CC BY 4.0 | others | kept aside too, but shown apart: other Train Ticket recordings were learned from |
| **New final recordings** (`live2.py`, seeds 70001 to 70240) | 192 and 48 healthy | the project's own | recorded here | **kept aside, opened once** |

- Nobody in this project had opened PetShop or AnoMod: neither name occurs in the repository or the notes. Only their file lists, licences and papers were read before this was written. The archives' checksums are in `final/round2_sealed.sha256`.
- The sides of round 1 (`SPLIT.md`) stay as they were. Nothing comes from `secant-audit/`, and no case the examiner reported is rebuilt.
- The new final recordings hold six kinds of fault that nothing before holds (log_flood, half_replicas, shrinking_pool, too_large, resolver_gone, swapping), the patterns this round aims at (too_small, crash_loop, hidden_store, held_back), known kinds, two at once, and healthy systems. The practice recordings hold the aimed-at patterns and healthy systems only, never one of the six.

## What counts as a win, fixed now

The whole of Secant with the new network against the whole of Secant as round 5 has it, on the same files, opened once after freezing:

1. **Real systems (PetShop and Social Network together), all the evidence:** more outages right, p below 0.05 in a paired exact test. A right answer names the service the authors name.
2. **New final recordings:** with all the evidence not fewer right; with 50, 25 and 10 percent taken together more right, p below 0.05.
3. **Sure and wrong:** not more, on the real systems and on the recordings, each counted over all four amounts of evidence.
4. **Healthy accused:** not more, on the real systems and on the recordings, each counted over all four amounts of evidence; and at no single amount more than 1 in 20 healthy systems beyond today's version.

How the real sets are handed over, also fixed now: measurements, requests and log lines in the same form as every other recording, one alert at the start of the fault, and never a file that names the fault. PetShop's availability is written as errors (requests times the share not answered), for both versions alike. Its map of services isn't handed over, because Secant doesn't read one in outages of services.

All four, or it is not a win. If the real sets turn out not to be readable by either version, point 1 counts as not met. Every figure is reported, also those that go against the network.
