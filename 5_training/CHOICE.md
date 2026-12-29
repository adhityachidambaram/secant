# What was chosen, and why (28 December 2026, before the final test was opened)

- Shape: the graph network with two rounds of listening and 48 numbers for each service. Averaged over three random starts it scored 0.932 on the choosing side, the same shape with more simulated outages 0.925 and 0.923, without listening to neighbours 0.922, on top of today's weights 0.92, the straight-line model over all numbers with the same mix 0.908, today's method fitted on the same outages 0.812.
- The first four differ by less than two random starts of one shape do (0.915 to 0.931), so the shape is not proven the best, only good enough. All networks are far ahead of today's method.
- Shipped: five networks of this shape, fitted on the learning and the choosing side with the same settings (5,000 steps, about a tenth of the outages drawn from the simulator), averaged.
- How belief becomes an answer was chosen with the three networks that never learned from the choosing side.
- Nothing is changed after the final test is opened.

## The rehearsal on the engine's round 6 (1,048 cases from 98 recordings with deploy lists, never learned from)

- First run: 900 right against 872 for round 5, but 2 sure and wrong, and the second cause of two outages listed less often.
- Two changes followed, still before the final test was opened: it is sure only from 0.90 (0.69 would have been enough on the choosing side), and a second cause is looked for among the next three places also where the first is clear.
- Second run: 920 right against 872, none sure and wrong. An extra cause is listed beside the named one in 23 cases against 14.
