# Abstract

**Context.** Tutoring and curriculum design: should a tutor teach, test or wait? This study addresses **Should a tutor teach, test or wait?** within the Active Inference Institute GNN program, field: Education.

**Approach.** - **Learner-disjoint response benchmark:** 256 synthetic learners (128 train,
  128 held-out), two prerequisite-ordered skills (12 trials each), latent
  mastery transitions, and a confusable misconception on skill 2. Both the
  fitted two-state BKT and a rolling mastery rule replay the identical
  observed response stream; only folds after 4 warm-up trials per skill are
  scored (16 predictions/learner).
- **BKT fit:** deterministic grid search on the 128 training learners for each
  skill (`p_init`, `p_transit`, `p_guess`, `p_slip`); no held-out learner is
  used for fitting.
- **Tutoring simulation:** 256 synthetic learners, fixed 12-session budget,
  **equal teaching time of 8 sessions** for `teach_fixed` and
  `test_teach_adaptive`; `wait` is a 0-teaching control. Adaptive policy uses
  four noisy tests (two per skill) and teaches the currently lower estimated
  mastery skill. Retention gap is 6 sessions with **forgetting removed by
  design**; retained mastery and expected assessment score are measured after
  the gap.
- **Sealed action boundary:** BKT/mastery predictors see only observed response
  streams; the tutoring policies receive learner action effects/test outcomes
  through the simulator; generated response streams and full synthetic states
  are locally regenerable from pinned seeds.

**Findings.** **Learner-held-out response log loss** (128 learners, 16 predictions each):

| Predictor | Mean log loss per learner | Per prediction |
|---|---:|---:|
| BKT (fit on train learners) | **7.8580** | **0.4911** |
| Rolling mastery rule | 8.3608 | 0.5226 |

Mastery minus BKT = **+0.5028** per learner, 95% t CI `[+0.3725, +0.6330]`;
mastery is worse for 96 learners, better for 32, tied 0. BKT wins here even
though its two-state fit omits the generator's confusable-misconception state.

**Synthetic tutoring simulation** (256 learners):

| Policy | Teaching/test/wait | Retained mastery | Expected retention score |
|---|---:|---:|---:|
| wait | 0 / 0 / 12 | 0.4323 | 0.4895 |
| teach_fixed | 8 / 0 / 4 | **0.7305** | **0.7035** |
| test_teach_adaptive | 8 / 4 / 0 | 0.7218 | 0.6977 |

Adaptive testing did **not** beat fixed teaching under equal teaching time:
retained mastery −0.0087 (95% CI `[-0.0108, -0.0066]`) and expected score
−0.0058 (`[-0.0073, -0.0044]`). Both active policies greatly exceed wait
(+0.2895/+0.2081 adaptive; +0.2982/+0.2140 fixed). In this fixture, noisy
diagnostic tests plus a misspecified update model slightly misallocate teaching
relative to even alternation; this is a negative result for the tested
adaptive rule, not evidence against adaptive tutoring in general.

Full tables: evidence/report.md (`evidence/report.md`), analysis.json (`evidence/analysis.json`).

**Scope.** All learners, test outcomes and action effects are synthetic; no ASSISTments
or other empirical learner records were used. The response generator includes
a confusable misconception that the two-state BKT omits. Tutoring action effects
are modeled, not estimated from observational logs; no causal tutoring or
empirical learner claim follows. Empirical validation requires a learner-
disjoint time-ordered response dataset with recorded hints/latency and
controlled action variation with delayed retention outcomes.

**Outlook.** The verified pilot and manuscript provide a reproducible baseline for follow-up analyses under the stated gate and release boundary. See [@fig:design], [@fig:results], [@fig:sensitivity] and [@fig:checks].

**Keywords:** education; paired simulation; evidence registry; reproducibility
