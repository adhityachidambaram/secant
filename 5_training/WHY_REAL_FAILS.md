# Why Secant misses on real systems

28 December 2026. All 118 outages of the three opened systems recorded by other people: TeaStore (41), PetShop (68), Social Network (9). "Secant" is round 6 (5892c40). My own figures, not marked by the examiner.

These systems are opened. Rules may be drawn from them, but a rule drawn from here has to prove itself on a system that isn't in this file.

## The answer

- **In most cases the evidence was there and Secant didn't use it.** In 113 of 118 outages at least one of the sick service's own numbers moved well beyond its usual swings.
- That alone isn't enough, because its neighbours' numbers move too. What counts is how often a sign points at the right one, and some do so far more often than Secant does.
- **Five of the 118 can't be solved from their data.** Nothing moves beyond its usual swings. There "no name" is the right answer, and Secant gives it.

| System | Secant right | Best single sign alone | How often that sign shows with nothing wrong |
|---|--:|--:|--:|
| TeaStore | 11 of 41 | memory fell by a fifth or more: 37 of 41 | 0 of 41 quiet stretches |
| PetShop | 20 of 68 | errors up: 25 of 68; average delay up: 24 of 68 | 21 and 7 of 52 |
| Social Network | 1 of 9 | requests fell to a quarter or less: 2 of 9 | 0 of 1 |

A single sign says nothing about how the others vote, so these are not rival versions of Secant. They show which evidence is worth reading.

## What goes wrong, and what a general rule would have to read

### 1. A service that was replaced or restarted (TeaStore, 34 outages; 11 right)

- **What happens:** the sick service comes back small or not at all. In 32 of the 34 its memory falls in one step, to between 9% and 75%, and in all 34 its requests fall to 4% or less. Its callers carry on and fail.
- **What Secant does:** it blames the caller with the errors, the web page (20 times), because the sick service itself reports no error and no delay.
- **Rule:** a sudden fall in a service's own memory is strong evidence against that service. With its requests gone at the same time, it was right in all 32 outages where both showed.
- **Rule:** a service that reports nothing is not healthy when its callers used to reach it and no longer do.
- **Beware:** a planned restart shows the same fall. It counts only together with failing callers or lost requests.

### 2. A database without requests of its own (TeaStore, 7 outages; 0 right)

- **What happens:** the database is held back (throttled 68% to 70% of the time instead of never: 3 outages) or its processor use rises about twentyfold (4 outages). Nobody records requests for it.
- **What Secant does:** it blames the service in front of it, and is sure about it in all seven.
- **Rule:** when a slow service has a neighbour that is seen only by its container, and that container is held back or suddenly busy, blame the neighbour. Right in 7 of 7; it showed in 1 of 41 quiet stretches.
- **At the very least:** never be sure about the service in front while such a neighbour exists.

### 3. A bystander that gets busy (TeaStore, 34 outages)

- **What happens:** the callers ask the lookup service again and again. It goes from no requests to dozens.
- **Rule:** requests that come from nowhere are a result of trouble, never its cause. This sign was strongest at the sick service in 0 of 34 outages.

### 4. A fault that hits one request in a hundred (PetShop, slow search: 10 outages, 0 right)

- **What happens:** the median and the 90% delay don't move at all. The 99% delay rises a hundredfold, and the average with it.
- **Partly my fault:** my converter handed over only the 50% and 90% delays. With all five delay columns round 6 finds 25 of 68 instead of 20, and accuses 7 instead of 4 of 52 quiet stretches.
- **Rule:** read the average and the 99% delay as well. The 99% delay ranks the search service first in 9 of these 10 outages.
- **Beware:** the 99% delay also jumps in 28 of 52 quiet stretches, the average in only 7. Use the 99% delay to choose between services, not to decide that something is wrong.

### 5. A slow part hidden behind its callers (PetShop, slow database table: 6 outages, 0 right)

- **What happens:** every caller up to the front page gets slower by the same time, and callers with quieter pasts stand out more.
- **Rule:** compare the added seconds, not only the added share. The deepest service that explains the others' added time is the one to blame. This needs to know who asks whom.
- **When no requests are recorded,** a map of services has to come from the people who run the system. PetShop has one, and Secant doesn't read it in service outages.

### 6. Small losses of answers (PetShop, 32 outages; 3 right)

- **What happens:** a service answers 97% to 99% instead of 100%. Other parts fail all the time (some functions 5 requests in every 5 minutes), so their counts look bigger.
- **Rule:** judge errors against the service's own past and as a share of its own requests. A part that always fails is not news.

### 7. Nothing to see (Social Network, 5 outages)

- **What happens:** three caches made smaller and two services killed, with about one request every five seconds. No reading, no request and no line changes.
- **Rule:** none. A version that names somebody here is guessing.

## What this means for training

- The network of round 2 had practised with systems of ours, where the sick service usually reports its own trouble. On real systems it mostly doesn't.
- The signs above are few, simple and carry meaning in any system. A small model over them may do more than a large network over many numbers. That is what round 3 tests, leaving out one whole system at a time.

# How far each sign can be trusted

"Seen" means more than six of the service's own usual swings, unless the name says otherwise.

### TeaStore: 41 outages, 41 quiet stretches

| Sign | Seen in outages | Strongest at the sick service | Seen at the sick service at all | Seen in quiet stretches |
|---|--:|--:|--:|--:|
| memory fell by a fifth or more | 37 | 37 | 37 | 0 |
| load fell to a quarter or less | 38 | 34 | 34 | 0 |
| memory fell and requests fell | 32 | 32 | 32 | 0 |
| requests fell to a quarter or less | 38 | 30 | 34 | 0 |
| cpu up | 30 | 21 | 23 | 0 |
| throttled up | 7 | 7 | 7 | 1 |
| held back or processor up, no requests of its own | 7 | 7 | 7 | 1 |
| diskio up | 14 | 6 | 10 | 0 |
| latency-50 up | 14 | 1 | 1 | 0 |
| latency-90 up | 26 | 1 | 1 | 0 |
| T.time up | 8 | 1 | 1 | 0 |
| came from nowhere | 34 | 0 | 0 | 0 |
| load up | 32 | 0 | 0 | 0 |
| error up | 23 | 0 | 0 | 0 |
| its requests fail | 23 | 0 | 1 | 0 |

### PetShop: 68 outages, 52 quiet stretches

| Sign | Seen in outages | Strongest at the sick service | Seen at the sick service at all | Seen in quiet stretches |
|---|--:|--:|--:|--:|
| error up | 52 | 25 | 32 | 21 |
| latency-avg up | 64 | 24 | 52 | 7 |
| latency-99 up | 64 | 20 | 45 | 28 |
| latency-95 up | 63 | 12 | 41 | 35 |
| latency-50 up | 45 | 8 | 20 | 4 |
| latency-90 up | 56 | 8 | 27 | 30 |
| load up | 38 | 1 | 4 | 14 |
| load fell to a quarter or less | 41 | 0 | 0 | 17 |

### Social: 9 outages, 1 quiet stretches

| Sign | Seen in outages | Strongest at the sick service | Seen at the sick service at all | Seen in quiet stretches |
|---|--:|--:|--:|--:|
| requests fell to a quarter or less | 2 | 2 | 2 | 0 |
| cpu up | 1 | 1 | 1 | 0 |
| memory fell by a fifth or more | 1 | 1 | 1 | 0 |
| its requests fail | 3 | 0 | 0 | 0 |
| T.time up | 1 | 0 | 0 | 1 |

# Case by case

"Place" is the sick service's rank among all services on that sign. PetShop's signs come from all five delay columns, its Secant answers from the two that were handed over in the test. Being first on one of a dozen signs is a low bar: an innocent service is usually first on another. The table above is the fairer measure.

## In short

| System | What the evidence shows of the sick service | Outages | Right | Wrong | No name |
|---|---|--:|--:|--:|--:|
| PetShop | among the first three | 7 | 3 | 2 | 2 |
| PetShop | hidden behind others | 8 | 1 | 5 | 2 |
| PetShop | it stands out most | 53 | 16 | 9 | 28 |
| Social Network | it stands out most | 4 | 1 | 2 | 1 |
| Social Network | nothing moves | 5 | 0 | 0 | 5 |
| TeaStore | it stands out most | 41 | 11 | 29 | 1 |

## TeaStore, every outage

| Case | Fault | Sick service | Its clearest signs | Read as | Round 6 |
|---|---|---|---|---|---|
| 20261016T002739Z_h1-image-cpu-throttle | cpu-throttle | teastore-image | memory fell to 25% (place 1); requests fell to 1% (place 1); disk (place 2) | it stands out most | wrong: teastore-webui |
| 20261016T002739Z_h2-recommender-oom | oom | teastore-recommender | memory fell to 9% (place 1); requests fell to 3% (place 1); processor (place 1) | it stands out most | right |
| 20261016T002739Z_h3-auth-jvm-heap | jvm-heap | teastore-auth | processor (place 1); memory fell to 32% (place 1); requests fell to 2% (place 1) | it stands out most | wrong: teastore-webui |
| 20261016T002739Z_h4-db-cpu-throttle | cpu-throttle | teastore-db | throttled (place 1) | it stands out most | wrong: teastore-persistence |
| 20261016T002739Z_h5-image-registry-misconfig | registry-misconfig | teastore-image | memory fell to 64% (place 1); requests fell to 2% (place 1); processor (place 2) | it stands out most | right |
| 20261016T002739Z_h6-recommender-down | down | teastore-recommender | requests fell to 2% (place 1) | it stands out most | no name |
| 20261016T151716Z_h1-image-cpu-throttle | cpu-throttle | teastore-image | memory fell to 25% (place 1); requests fell to 2% (place 1) | it stands out most | wrong: teastore-webui |
| 20261016T151716Z_h2-recommender-oom | oom | teastore-recommender | disk (place 1); memory fell to 9% (place 1); requests fell to 1% (place 1) | it stands out most | wrong: teastore-persistence |
| 20261016T151716Z_h3-auth-jvm-heap | jvm-heap | teastore-auth | processor (place 1); memory fell to 34% (place 1); requests fell to 2% (place 1) | it stands out most | wrong: teastore-webui |
| 20261016T151716Z_h4-db-cpu-throttle | cpu-throttle | teastore-db | throttled (place 1); memory fell to 61% (place 1) | it stands out most | wrong: teastore-persistence |
| 20261016T151716Z_h5-image-registry-misconfig | registry-misconfig | teastore-image | memory fell to 75% (place 1); requests fell to 2% (place 1); processor (place 2) | it stands out most | wrong: teastore-webui |
| 20261016T151716Z_h6-recommender-down | down | teastore-recommender | requests fell to 3% (place 1) | it stands out most | wrong: teastore-persistence |
| 20261016T223053Z_g1-auth-cpu-throttle | cpu-throttle | teastore-auth | memory fell to 23% (place 1); requests fell to 1% (place 1) | it stands out most | wrong: teastore-webui |
| 20261016T223053Z_g2-persistence-down | down | teastore-persistence | memory fell to 67% (place 1); requests fell to 1% (place 1) | it stands out most | wrong: teastore-webui |
| 20261016T223053Z_g3-image-memory-limit | memory-limit | teastore-image | disk (place 1); memory fell to 16% (place 1); requests fell to 3% (place 1) | it stands out most | right |
| 20261016T223053Z_g4-db-memory-limit | memory-limit | teastore-db | throttled (place 1); processor (place 1); memory fell to 19% (place 1) | it stands out most | wrong: teastore-persistence |
| 20261016T223053Z_g5-recommender-cpu-throttle | cpu-throttle | teastore-recommender | memory fell to 13% (place 1); requests fell to 1% (place 1); processor (place 1) | it stands out most | right |
| 20261016T223053Z_g6-persistence-jvm-heap | jvm-heap | teastore-persistence | memory fell to 29% (place 1); requests fell to 3% (place 1); processor (place 1) | it stands out most | wrong: teastore-webui |
| 20261017T050131Z_g1-auth-cpu-throttle | cpu-throttle | teastore-auth | memory fell to 14% (place 1); requests fell to 1% (place 2) | it stands out most | wrong: teastore-webui |
| 20261017T050131Z_g2-persistence-down | down | teastore-persistence | memory fell to 75% (place 1); requests fell to 1% (place 1) | it stands out most | wrong: teastore-webui |
| 20261017T050131Z_g3-image-memory-limit | memory-limit | teastore-image | memory fell to 15% (place 1); requests fell to 1% (place 1); processor (place 1) | it stands out most | right |
| 20261017T050131Z_g4-db-memory-limit | memory-limit | teastore-db | throttled (place 1); processor (place 1); memory fell to 18% (place 1) | it stands out most | wrong: teastore-persistence |
| 20261017T050131Z_g5-recommender-cpu-throttle | cpu-throttle | teastore-recommender | memory fell to 14% (place 1); requests fell to 0% (place 1); processor (place 1) | it stands out most | right |
| 20261017T050131Z_g6-persistence-jvm-heap | jvm-heap | teastore-persistence | memory fell to 34% (place 1); requests fell to 2% (place 1); processor (place 1) | it stands out most | wrong: teastore-webui |
| early_20261013T051436Z_h3-auth-jvm-heap | jvm-heap | teastore-auth | processor (place 1); memory fell to 31% (place 1); requests fell to 3% (place 2) | it stands out most | wrong: teastore-webui |
| early_20261013T061915Z_g1-auth-cpu-throttle | cpu-throttle | teastore-auth | memory fell to 20% (place 1); requests fell to 2% (place 2) | it stands out most | wrong: teastore-webui |
| early_20261013T061915Z_g2-persistence-down | down | teastore-persistence | memory fell to 75% (place 1); requests fell to 3% (place 1) | it stands out most | wrong: teastore-webui |
| early_20261013T061915Z_g3-image-memory-limit | memory-limit | teastore-image | memory fell to 15% (place 1); requests fell to 3% (place 1); processor (place 1) | it stands out most | right |
| early_20261013T061915Z_g4-db-memory-limit | memory-limit | teastore-db | throttled (place 1); processor (place 1); memory fell to 20% (place 1) | it stands out most | wrong: teastore-persistence |
| early_20261013T061915Z_g5-recommender-cpu-throttle | cpu-throttle | teastore-recommender | memory fell to 14% (place 1); requests fell to 0% (place 1); processor (place 1) | it stands out most | right |
| early_20261013T061915Z_g6-persistence-jvm-heap | jvm-heap | teastore-persistence | memory fell to 32% (place 1); requests fell to 1% (place 1); processor (place 1) | it stands out most | wrong: teastore-webui |
| early_20261013T143247Z_g1-auth-cpu-throttle | cpu-throttle | teastore-auth | memory fell to 20% (place 1); requests fell to 3% (place 1); disk (place 1) | it stands out most | wrong: teastore-webui |
| early_20261013T143247Z_g2-persistence-down | down | teastore-persistence | memory fell to 75% (place 1); requests fell to 2% (place 1) | it stands out most | wrong: teastore-webui |
| early_20261013T143247Z_g3-image-memory-limit | memory-limit | teastore-image | memory fell to 17% (place 1); requests fell to 2% (place 1); processor (place 1) | it stands out most | right |
| early_20261013T143247Z_g4-db-memory-limit | memory-limit | teastore-db | throttled (place 1); processor (place 1); memory fell to 28% (place 1) | it stands out most | wrong: teastore-persistence |
| early_20261013T143247Z_g5-recommender-cpu-throttle | cpu-throttle | teastore-recommender | memory fell to 14% (place 1); requests fell to 3% (place 1); processor (place 1) | it stands out most | right |
| early_20261013T143247Z_g6-persistence-jvm-heap | jvm-heap | teastore-persistence | memory fell to 38% (place 1); requests fell to 2% (place 1); processor (place 1) | it stands out most | wrong: teastore-webui |
| early_20261016T075241Z_h1-image-cpu-throttle | cpu-throttle | teastore-image | memory fell to 26% (place 1); requests fell to 0% (place 1) | it stands out most | wrong: teastore-webui |
| early_20261016T075241Z_h3-auth-jvm-heap | jvm-heap | teastore-auth | median delay (place 1); request time (place 1); 90% delay (place 1) | it stands out most | wrong: teastore-webui |
| early_20261016T075241Z_h4-db-cpu-throttle | cpu-throttle | teastore-db | throttled (place 1) | it stands out most | wrong: teastore-persistence |
| early_20261016T075241Z_h5-image-registry-misconfig | registry-misconfig | teastore-image | memory fell to 71% (place 1); requests fell to 1% (place 1); processor (place 1) | it stands out most | right |

## PetShop, every outage

| Case | Fault | Sick service | Its clearest signs | Read as | Round 6 |
|---|---|---|---|---|---|
| hightraffic_test0 | latency | lambdastatusupdater | average delay (place 1); 90% delay (place 1); median delay (place 2) | it stands out most | right |
| hightraffic_test1 | latency | lambdastatusupdater | 90% delay (place 2); 90% delay (place 3); 95% delay (place 3) | among the first three | right |
| hightraffic_test10 | availability | payforadoption | errors (place 1); 95% delay (place 11); 99% delay (place 13) | it stands out most | no name |
| hightraffic_test11 | availability | lambdastatusupdater | errors (place 1); errors (place 1) | it stands out most | no name |
| hightraffic_test12 | availability | payforadoption | errors (place 1); 95% delay (place 9); 99% delay (place 14) | it stands out most | no name |
| hightraffic_test13 | availability | lambdastatusupdater | errors (place 1); errors (place 1) | it stands out most | no name |
| hightraffic_test14 | availability | petlistadoptions | errors (place 1) | it stands out most | wrong: lambda_step_priceLessThan55 |
| hightraffic_test15 | availability | petlistadoptions | errors (place 2) | among the first three | wrong: lambda_step_priceLessThan55 |
| hightraffic_test16 | availability | petlistadoptions | errors (place 1) | it stands out most | wrong: AWS::StepFunctions::StateMachine |
| hightraffic_test17 | availability | petlistadoptions | errors (place 1); 95% delay (place 10) | it stands out most | no name |
| hightraffic_test2 | latency | lambdastatusupdater | average delay (place 2); 90% delay (place 2); 95% delay (place 3) | among the first three | right |
| hightraffic_test3 | latency | petInfo | average delay (place 7); 99% delay (place 8); 95% delay (place 14) | hidden behind others | wrong: lambda_step_priceLessThan55 |
| hightraffic_test4 | latency | lambdastatusupdater | median delay (place 2); average delay (place 3); 90% delay (place 3) | among the first three | right |
| hightraffic_test5 | latency | petInfo | average delay (place 6); 95% delay (place 6); 99% delay (place 8) | hidden behind others | wrong: servi-lista.us-west-2.elb.amazonaw |
| hightraffic_test6 | latency | payforadoption | median delay (place 6); average delay (place 6); 90% delay (place 7) | hidden behind others | wrong: lambda_step_priceGreaterThan55_AWS |
| hightraffic_test7 | latency | payforadoption | average delay (place 7); median delay (place 8); 90% delay (place 9) | hidden behind others | wrong: servi-petsi.us-west-2.elb.amazonaw |
| hightraffic_test8 | latency | payforadoption | average delay (place 6); median delay (place 7); 90% delay (place 7) | hidden behind others | right |
| hightraffic_test9 | latency | payforadoption | average delay (place 2); 90% delay (place 5); median delay (place 6) | among the first three | wrong: lambda_step_priceLessThan55_AWS::L |
| hightraffic_train0 | latency | PetSearch | 99% delay (place 1); average delay (place 1); 90% delay (place 6) | it stands out most | wrong: servi-petsi.us-west-2.elb.amazonaw |
| hightraffic_train1 | latency | PetSearch | 99% delay (place 1); average delay (place 7); 95% delay (place 8) | it stands out most | wrong: lambda_step_priceGreaterThan55_AWS |
| hightraffic_train2 | latency | PetSearch | 99% delay (place 1); average delay (place 2); 95% delay (place 3) | it stands out most | wrong: AWS::StepFunctions::StateMachine |
| hightraffic_train3 | latency | PetSearch | 99% delay (place 1); average delay (place 4); 95% delay (place 7) | it stands out most | wrong: lambda_step_priceGreaterThan55_AWS |
| hightraffic_train4 | availability | PetSearch | errors (place 1); errors (place 2); average delay (place 6) | it stands out most | no name |
| hightraffic_train5 | availability | PetSearch | errors (place 1); errors (place 3); 99% delay (place 3) | it stands out most | wrong: lambda_step_priceLessThan55 |
| hightraffic_train6 | availability | PetSearch | errors (place 1); errors (place 2); 99% delay (place 2) | it stands out most | no name |
| hightraffic_train7 | availability | PetSearch | errors (place 1); 99% delay (place 3); errors (place 4) | it stands out most | no name |
| lowtraffic_test0 | latency | petInfo | 99% delay (place 5); average delay (place 5); 95% delay (place 5) | hidden behind others | no name |
| lowtraffic_test1 | latency | lambdastatusupdater | average delay (place 1); 95% delay (place 1); median delay (place 2) | it stands out most | right |
| lowtraffic_test10 | availability | petlistadoptions | errors (place 1) | it stands out most | no name |
| lowtraffic_test11 | availability | petlistadoptions | errors (place 2) | among the first three | no name |
| lowtraffic_test12 | availability | payforadoption | errors (place 1); 90% delay (place 1); 95% delay (place 2) | it stands out most | right |
| lowtraffic_test13 | availability | petlistadoptions | errors (place 1) | it stands out most | no name |
| lowtraffic_test14 | availability | lambdastatusupdater | errors (place 1); errors (place 1); average delay (place 1) | it stands out most | no name |
| lowtraffic_test15 | availability | lambdastatusupdater | errors (place 1); errors (place 1); 99% delay (place 1) | it stands out most | no name |
| lowtraffic_test16 | availability | payforadoption | errors (place 1); 95% delay (place 1); 99% delay (place 3) | it stands out most | no name |
| lowtraffic_test17 | availability | petlistadoptions | errors (place 1) | it stands out most | no name |
| lowtraffic_test2 | latency | payforadoption | 90% delay (place 1); median delay (place 1); average delay (place 1) | it stands out most | right |
| lowtraffic_test3 | latency | payforadoption | 90% delay (place 1); median delay (place 1); average delay (place 1) | it stands out most | right |
| lowtraffic_test4 | latency | payforadoption | median delay (place 1); 90% delay (place 1); average delay (place 1) | it stands out most | right |
| lowtraffic_test5 | latency | lambdastatusupdater | average delay (place 1); 95% delay (place 1); median delay (place 2) | it stands out most | right |
| lowtraffic_test6 | latency | petInfo | 99% delay (place 6); average delay (place 6); 95% delay (place 6) | hidden behind others | no name |
| lowtraffic_test7 | latency | lambdastatusupdater | average delay (place 1); 95% delay (place 1); median delay (place 2) | it stands out most | right |
| lowtraffic_test8 | latency | lambdastatusupdater | average delay (place 1); 95% delay (place 1); 99% delay (place 1) | it stands out most | right |
| lowtraffic_test9 | latency | payforadoption | 90% delay (place 1); median delay (place 1); average delay (place 1) | it stands out most | right |
| lowtraffic_train0 | latency | PetSearch | 99% delay (place 1); average delay (place 1); 95% delay (place 4) | it stands out most | no name |
| lowtraffic_train1 | latency | PetSearch | 99% delay (place 1); average delay (place 1) | it stands out most | no name |
| lowtraffic_train2 | latency | PetSearch | 99% delay (place 1); average delay (place 2) | it stands out most | wrong: servi-searc.us-west-2.elb.amazonaw |
| lowtraffic_train3 | latency | PetSearch | 99% delay (place 1); average delay (place 1); 95% delay (place 3) | it stands out most | no name |
| lowtraffic_train4 | availability | PetSearch | errors (place 1); 95% delay (place 1); average delay (place 1) | it stands out most | no name |
| lowtraffic_train5 | availability | PetSearch | errors (place 1); 99% delay (place 1); average delay (place 2) | it stands out most | no name |
| lowtraffic_train6 | availability | PetSearch | errors (place 1); 90% delay (place 1); 95% delay (place 1) | it stands out most | right |
| lowtraffic_train7 | availability | PetSearch | errors (place 1); 95% delay (place 1); 99% delay (place 1) | it stands out most | no name |
| temporaltraffic1_test0 | latency | payforadoption | median delay (place 1); average delay (place 1); 90% delay (place 2) | it stands out most | right |
| temporaltraffic1_test1 | latency | petInfo | 95% delay (place 5); 99% delay (place 6); average delay (place 6) | hidden behind others | wrong: servi-searc.us-west-2.elb.amazonaw |
| temporaltraffic1_test2 | latency | lambdastatusupdater | median delay (place 1); 95% delay (place 1); average delay (place 2) | it stands out most | right |
| temporaltraffic1_test3 | availability | payforadoption | errors (place 1); 95% delay (place 1); 90% delay (place 3) | it stands out most | right |
| temporaltraffic1_test4 | availability | petlistadoptions | errors (place 1) | it stands out most | no name |
| temporaltraffic1_test5 | availability | lambdastatusupdater | errors (place 1); errors (place 2) | it stands out most | no name |
| temporaltraffic1_train0 | latency | PetSearch | average delay (place 1) | it stands out most | no name |
| temporaltraffic1_train1 | availability | PetSearch | errors (place 1); 99% delay (place 1); average delay (place 1) | it stands out most | wrong: servi-searc.us-west-2.elb.amazonaw |
| temporaltraffic2_test0 | latency | petInfo | average delay (place 3); 95% delay (place 3); 99% delay (place 6) | among the first three | no name |
| temporaltraffic2_test1 | latency | lambdastatusupdater | median delay (place 1); average delay (place 1); 90% delay (place 1) | it stands out most | right |
| temporaltraffic2_test2 | latency | payforadoption | average delay (place 1); median delay (place 1); 90% delay (place 2) | it stands out most | right |
| temporaltraffic2_test3 | availability | lambdastatusupdater | errors (place 1); errors (place 1); 99% delay (place 1) | it stands out most | no name |
| temporaltraffic2_test4 | availability | petlistadoptions | errors (place 1) | it stands out most | no name |
| temporaltraffic2_test5 | availability | payforadoption | errors (place 1); 95% delay (place 2); average delay (place 2) | it stands out most | no name |
| temporaltraffic2_train0 | latency | PetSearch | 99% delay (place 1); average delay (place 1) | it stands out most | no name |
| temporaltraffic2_train1 | availability | PetSearch | errors (place 1); 95% delay (place 1); 99% delay (place 1) | it stands out most | no name |

## Social Network, every outage

| Case | Fault | Sick service | Its clearest signs | Read as | Round 6 |
|---|---|---|---|---|---|
| social_Code_Stop_MediaService | Code_Stop | media-service | requests fell to 0% (place 1) | it stands out most | wrong: nginx-thrift |
| social_Code_Stop_TextService | Code_Stop | text-service | requests fell to 0% (place 1) | it stands out most | right |
| social_Code_Stop_UserService | Code_Stop | user-service | processor (place 1) | it stands out most | wrong: social-graph-service |
| social_DB_Redis_CacheLimit_HomeTimeline | DB_Redis_CacheLimit | home-timeline-redis | nothing beyond its usual swings | nothing moves | no name |
| social_DB_Redis_CacheLimit_SocialGraph | DB_Redis_CacheLimit | social-graph-redis | nothing beyond its usual swings | nothing moves | no name |
| social_DB_Redis_CacheLimit_UserTimeline | DB_Redis_CacheLimit | user-timeline-redis | nothing beyond its usual swings | nothing moves | no name |
| social_Svc_Kill_Media | Svc_Kill | media-service | nothing beyond its usual swings | nothing moves | no name |
| social_Svc_Kill_SocialGraph | Svc_Kill | social-graph-service | memory fell to 18% (place 1) | it stands out most | no name |
| social_Svc_Kill_UserTimeline | Svc_Kill | user-timeline-service | nothing beyond its usual swings | nothing moves | no name |
