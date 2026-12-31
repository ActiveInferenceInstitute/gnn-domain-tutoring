# Methods

## Question and first slice

“Should a tutor teach, test or wait?” This synthetic pilot clears the local
gate: a learner-disjoint time-ordered split lets a mastery baseline and BKT
replay the same response stream; the simulation compares delayed retention
under equal teaching time with forgetting removed. It explicitly defers
empirical tutoring claims until real learner response streams and controlled
action variation are available.

## Fixed choices

- **Response streams:** 256 synthetic learners, seeded 11000–11255; 12 trials
  for skill 1 followed by 12 for skill 2. Latent binary mastery transitions with
  learning 0.18 / 0.14 (0.08 if confused) and forgetting 0.02 during stream
  generation; response slip 0.10, guess 0.20 (0.05 for confused skill-2
  unmastered). Learner split: IDs 0–127 train, 128–255 held out; no overlap.
- **BKT:** two-state fit per skill on training learners by deterministic grid
  search over p_init {0.2,0.4,0.6,0.8}, p_transit {0.05,0.1,0.2,0.3,0.4},
  p_guess {0.05,0.1,0.2,0.3}, p_slip {0.05,0.1,0.2,0.3}. After each response the
  posterior mastery updates with the standard BKT learning transition
  `p_mastered = posterior + (1 - posterior) * p_transit` (a mastered learner
  stays mastered). Filter predictions replay the same observed response stream;
  score trials 4–11 per skill (16 predictions/learner).
- **Mastery baseline:** rolling window 4; predictive probability
  (corrects+1)/(n+2), clipped [0.02, 0.98]; identical held-out response stream.
- **Tutoring simulation:** 256 synthetic learners seeds 51000–51255; initial
  mastery same two-skill distribution; 12 total sessions. `wait` = 12 waits;
  `teach_fixed` = 8 alternating-skill teaches then 4 waits;
  `test_teach_adaptive` = 4 tests (2 per skill) then 8 adaptive teaches to the
  lower posterior-estimated mastery skill with a fixed model gain 0.16. Both
  active policies have **8 teaching sessions** (equal teaching time) and all
  three policies total **12 sessions**. Retention gap 6 sessions with
  forgetting removed; retained mastery = mean final skill mastery; expected
  retention score = expected correctness on a mixed two-skill assessment.
- **Uncertainty:** 95% t intervals across held-out learners (df=127) or
  simulated learners (df=255); these are synthetic paired units.

## Findings

1. **Response benchmark:** BKT mean total log loss 7.5435 vs mastery 8.3608;
   mastery−BKT +0.8173, CI [+0.5927, +1.0419]; mastery worse in 98/128 learners.
   BKT captures temporal learning despite omitting the generator's explicit
   misconception state.
2. **Retention simulation:** fixed teaching 0.7305 retained mastery vs adaptive
   testing 0.7218 (difference −0.0087, CI [−0.0108, −0.0066]), both far above
   wait 0.4323. Adaptive testing is slightly worse under equal teaching time;
   this is a negative result for the tested noisy diagnostic/update policy, not
   a general policy conclusion.
3. **Budget integrity:** fixed/adaptive each use exactly 8 teaching sessions
   and all policies use exactly 12 total sessions; wait uses 0 teaching; no
   forgetting occurs during the retention gap by construction.
4. **Gate satisfied locally:** learner split disjoint; shared response stream
   replay; BKT fit completed for two skills; finite predictions; equal teaching
   time; replay-verified evidence.

## Promotion gate disposition

**Locally satisfied:** learner-disjoint time-ordered split, mastery baseline
replay on same stream, equal-teaching-time delayed retention simulation with
forgetting removed, deterministic tests and evidence replay.

**Remains out of scope:** versioned ASSISTments or other empirical response/hint/
latency data; controlled action variation; external learner validation; causal
tutoring effect claims. Synthetic learners and modeled action effects do not
establish a real tutoring intervention.

## Limitations

- Synthetic streams and synthetic action effects; no ASSISTments records used.
- Two skills only; BKT two-state fit omits explicit misconception state, and
  adaptive policy update uses a misspecified fixed gain model.
- Retention gap has forgetting removed by design, so delayed retention equals
  final state; no empirical forgetting or transfer model.
- No learner demographics/clustering; no remote, public, merged or archival
  action; prior receipts preserved.
