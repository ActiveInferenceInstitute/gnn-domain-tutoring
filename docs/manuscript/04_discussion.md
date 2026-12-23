# Discussion

## What the evidence supports

**Learner-held-out response log loss** (128 learners, 16 predictions each):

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

The comparison is bounded by the recorded gate and release boundary: Release a prerequisite graph and a trace of why each item was selected. Logged choices cannot identify the effect of tutoring actions absent from the records. Reserve causal claims for controlled evaluation.

## Relation to prior work and program context

The anchors recorded for this study @anchor11x1; @anchor11x2 provide the domain framing; methodological and provenance practice follows [@morris2019simulation; @nosek2018preregistration; @gnnsoftware; @ontologyvfive; @fepsoftware]. The pilot does not claim empirical or field validation beyond its synthetic or constructed fixtures.

## Threats to validity and limitations

- Synthetic streams and synthetic action effects; no ASSISTments records used.
- Two skills only; BKT two-state fit omits explicit misconception state, and
  adaptive policy update uses a misspecified fixed gain model.
- Retention gap has forgetting removed by design, so delayed retention equals
  final state; no empirical forgetting or transfer model.
- No learner demographics/clustering; no remote, public, merged or archival
  action; prior receipts preserved.

## Implications and next tests

The study's scale path is: Begin with two prerequisite skills and a confusable misconception. Scale to courses where the teacher infers a learner model and students infer which explanations help them. Next tests should preserve the committed gate, separate synthetic fixtures from empirical data, and evaluate acquisition, inference or policy alternatives under matched budgets.

## Conclusion

Tutoring and curriculum design is a verified, reproducible local study. Its headline results, gate checks and limitations are recorded in the committed evidence and summarized in the results; empirical and deployment claims remain outside this pilot unless independently validated.
