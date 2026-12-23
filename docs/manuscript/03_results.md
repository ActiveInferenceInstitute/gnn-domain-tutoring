# Results

Primary evidence is shown in [@fig:results], secondary comparison in [@fig:sensitivity] and gate verification in [@fig:checks].

Local exploratory synthetic pilot for GNN Research Study 11. No remote write or public release occurred.

## Gate checks

- Learner-disjoint split: **True** (128 train / 128 held out).
- Same response stream replayed by BKT and mastery predictors: **True**.
- BKT fit completed for both skills: **True**; predictions finite: **True**.
- Equal teaching time (8 sessions) for fixed and adaptive: **True**; all policies total 12 sessions: **True**.
- Wait control teaching sessions: **True**; forgetting removed in retention gap: **True**.

## Learner-held-out response log loss (128 learners; 16 held-out predictions each)

| Predictor | Mean log loss per learner | Per-prediction |
|---|---:|---:|
| BKT (fitted on 128 train learners) | 7.8580 | 0.4911 |
| Rolling mastery rule | 8.3608 | 0.5226 |

Paired difference (mastery − BKT): **+0.5028** per learner, 95% t CI [+0.3725, +0.6330]; mastery lower 32, higher 96, tied 0.

### Fitted BKT parameters

| Skill | p_init | p_transit | p_guess | p_slip | Train NLL |
|---:|---:|---:|---:|---:|---:|
| 1 | 0.4 | 0.1 | 0.3 | 0.05 | 816.012 |
| 2 | 0.4 | 0.05 | 0.2 | 0.1 | 784.846 |

## Synthetic tutoring simulation (256 learners; equal total 12 sessions; 8 teaching sessions for fixed/adaptive)

| Policy | Teaching / test / wait | Retained mastery | Expected retention score |
|---|---:|---:|---:|
| wait | 0 / 0 / 12 | 0.4323 | 0.4895 |
| teach_fixed | 8 / 0 / 4 | 0.7305 | 0.7035 |
| test_teach_adaptive | 8 / 4 / 0 | 0.7218 | 0.6977 |

### Paired retention differences (left minus right across 256 learners)

| Pair | Metric | Left | Right | Difference | 95% t CI |
|---|---|---:|---:|---:|---|
| test_teach_adaptive_minus_teach_fixed | retained_mastery | 0.7218 | 0.7305 | -0.0087 | [-0.0108, -0.0066] |
| test_teach_adaptive_minus_teach_fixed | expected_retention_score | 0.6977 | 0.7035 | -0.0058 | [-0.0073, -0.0044] |
| test_teach_adaptive_minus_wait | retained_mastery | 0.7218 | 0.4323 | +0.2895 | [+0.2799, +0.2992] |
| test_teach_adaptive_minus_wait | expected_retention_score | 0.6977 | 0.4895 | +0.2081 | [+0.2013, +0.2150] |
| teach_fixed_minus_wait | retained_mastery | 0.7305 | 0.4323 | +0.2982 | [+0.2886, +0.3079] |
| teach_fixed_minus_wait | expected_retention_score | 0.7035 | 0.4895 | +0.2140 | [+0.2072, +0.2208] |

## Interpretation boundary

Learner streams, test outcomes and action effects are synthetic; no ASSISTments or other empirical learner records were used. The response benchmark fits a two-state BKT per skill without an explicit misconception state, so the generator's confusable-misconception stress is misspecified for BKT. Action effects are modeled, not identified from logs; causal tutoring claims require controlled action variation and delayed retention data.
