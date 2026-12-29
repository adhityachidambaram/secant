# Round 2: what was chosen, and why (28 December 2026, before anything kept aside was opened)

Score on the choosing side (ten groups, whole evidence as much as all thinner copies together). TeaStore and round 1's 216 recordings are on it and were not learned from.

| Trained with | Score, by random start |
|---|---|
| nothing: today's weights | 0.668 |
| nothing: the plain rule | 0.564 |
| without the new drawn outages | 0.800 |
| with them, but round 1's 115 numbers | 0.914 |
| with them and the 18 new numbers | 0.925 |
| and the 120 practice recordings | 0.932, 0.937 |
| and healthy systems counting double | 0.939, 0.942 |
| three rounds of listening, 64 wide | 0.941 |
| 64 wide, more dropped out | 0.934 |
| and pages of several sorts drawn | 0.940, 0.935, 0.939 |
| and healthy systems counting double as well | 0.936, 0.941, 0.934 |
| and half as many drawn outages in the mix (**taken**) | 0.939, 0.939, 0.935 |

- What helps is the practice, not the shape: without the new drawn outages TeaStore stays at 27%, with them it is 95% to 98%.
- TeaStore's pattern gave the idea for that practice, so its score here is no clean test. That is what PetShop and Social Network are for.
- Everything from 0.934 to 0.942 differs by no more than random starts do. Taken: two rounds, 48 wide, all practice, healthy systems counting double, half as many drawn outages in the mix. A first pick with the full share was put into Secant and failed two of Secant's own tests: it had grown too shy, above all with a service that only writes far too many lines (1 of 7 against 7 of 7 today). With half the share that kind comes back to 5 of 7 and real recordings as a whole gain.
- It names a service from 1.4 times the belief in nobody. Higher bars (2 or 3) score the same, blame healthy systems 1% less and miss 1% more outages; the same two tests asked for the lower one. Sure from 0.90, as in round 1.
- Shipped: five of these, fitted on the learning and the choosing side, 6,000 steps, averaged.
- All of this was settled before PetShop, AnoMod or the new final recordings were opened.
- One rule of the engine changes with the network on: "asks a callee again after a good answer" counts only where the service did so in at most 2% of its requests before. In 10 of TeaStore's 41 quiet stretches it had blamed a service that always does this. With today's weights nothing changes.
