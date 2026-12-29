# Signs learned on real systems, on round 10 (3 patches, on top of outages-on-round10)

- **Apply:** after the 4 patches in patches/outages-on-round10/, `git am 000*.patch`. Nothing in frontend/ or web/. Not marked by the examiner. Not pushed.
- **Switch:** `SECANT_POINTS=off` gives the order without them. Default on.
- **Mine is patch 3:** a busy container that no recorded request reaches is not put first (W1's repair holds), a sign that names one by itself stays, and a service without readings is not outvoted.

| Checked (my figures) | Off | On |
|---|--:|--:|
| PetShop, Amazon, with all delay columns: outages right | 25 of 68 | 37 of 68 |
| ... quiet stretches blamed | 7 of 52 | 7 of 52 |
| TeaStore: outages right | 32 of 41 | 33 of 41 |
| ... quiet stretches blamed | 29 of 41 | 29 of 41 |
| The trainer's own recordings: outages right | 125 of 192 | 131 of 192 |
| ... healthy blamed | 15 of 48 | 15 of 48 |
| Secant's recorded systems in the repository (1,862) | 1,738 | 1,732 |
| Made-up recordings in the real style, full evidence | 22 of 28 | 24 of 28 |
| ... the sick service has no readings | 9 of 28 | 11 of 28 (7 before patch 3) |

- **It never gives a sure answer** where it changes the first place, and healthy cases don't change.
- **Loss:** 13 of the repository's recorded systems get worse and 7 better, mostly long pauses.
- **Caution:** PetShop and TeaStore were among the systems these signs learned from, so their gains flatter. The hidden exam decides.
- **Tests:** the whole suite with them: 1,124 pass, 1 skipped. Style check passes.
