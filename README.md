# Tutoring and curriculum design: should a tutor teach, test or wait?

[Read the paper](paper/gnn-domain-tutoring.pdf) · [Manuscript source](docs/manuscript/) · [Reproduce the work](docs/release.md) · [Evidence](evidence/) · [Source release v2026.12.23](https://github.com/ActiveInferenceInstitute/gnn-domain-tutoring/tree/v2026.12.23)

Daniel Ari Friedman · Active Inference Institute · [daniel@activeinference.institute](mailto:daniel@activeinference.institute)

**Preprint** · [DOI 10.5281/zenodo.25580569](https://doi.org/10.5281/zenodo.25580569) · [Concept DOI 10.5281/zenodo.25580568](https://doi.org/10.5281/zenodo.25580568) · [Zenodo record 25580569](https://zenodo.org/records/25580569) · [alphaXiv AI Track discussion](https://www.alphaxiv.org/abs/2612.tutoring-curriculum-design-active-inference) · [Source release v2026.12.23](https://github.com/ActiveInferenceInstitute/gnn-domain-tutoring/releases/tag/v2026.12.23) · [Offline HTML](paper/gnn-domain-tutoring.html) · [Source on main](https://github.com/ActiveInferenceInstitute/gnn-domain-tutoring/tree/main)

**Status: published research preprint; DOI [10.5281/zenodo.25580569](https://doi.org/10.5281/zenodo.25580569) · Source release [v2026.12.23](https://github.com/ActiveInferenceInstitute/gnn-domain-tutoring/tree/v2026.12.23).** Publication-ready manuscript for Tutoring and curriculum design in the Active Inference Institute GNN domain series, with the verified pilot code, pinned evidence, tests, historical receipt, six-chapter manuscript and tracked PDF, HTML and offline receipt.

## Question

Should a tutor teach, test or wait?

## Findings

**Learner-held-out response log loss** (128 learners, 16 predictions each):

| Predictor | Mean log loss per learner | Per prediction |
|---|---:|---:|
| BKT (fit on train learners) | **7.5435** | **0.4715** |
| Rolling mastery rule | 8.3608 | 0.5226 |

Mastery minus BKT = **+0.8173** per learner, 95% t CI `[+0.5927, +1.0419]`;
mastery is worse for 98 learners, better for 30, tied 0. BKT wins here even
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

## Reproduce

```sh
PYTHON=python3.15 sh run.sh check
PYTHON=python3.14 sh run.sh check
PYTHON=python3.15 sh run.sh evidence
PYTHON=python3.15 sh run.sh paper   # requires TEMPLATE_ROOT pinned Template checkout
```

`sh run.sh check` runs the pilot tests plus publication checks. `sh run.sh evidence` verifies the committed evidence manifest and source hashes. The tracked artifacts are `paper/gnn-domain-tutoring.pdf`, `paper/gnn-domain-tutoring.html` and `paper/receipt.json`.

## Scope and boundary

Release a prerequisite graph and a trace of why each item was selected. Logged choices cannot identify the effect of tutoring actions absent from the records. Reserve causal claims for controlled evaluation.

See `docs/review.md` and `docs/claims.md` for limitations and claim provenance. Data and software provenance follow citation and FAIR-data practice.

### Replay after the pilot gate correction

The release evidence and its source hashes remain pinned to the original
publication. The current replay source hashes are in `replay.json`, alongside
the SHA-256 of the release evidence manifest. Use `sh run.sh evidence` to
check the hashes and `sh run.sh verify` to reproduce the original outputs.
To regenerate the current source hashes, run
`python -m tutoring_study.study run --out NEW_DIRECTORY` and take the
`code_files` from the fresh manifest after checking that the evidence hashes
still match the published files.
