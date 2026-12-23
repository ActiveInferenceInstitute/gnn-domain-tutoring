# Reproducibility

## Environment and commands

Use Python 3.14 or 3.15 from the repository root and run checks under both interpreters:

```sh
PYTHON=python3.15 sh run.sh check
PYTHON=python3.14 sh run.sh check
PYTHON=python3.15 sh run.sh evidence
PYTHON=python3.15 sh run.sh paper
```

`sh run.sh check` runs the pilot unit tests plus publication metadata checks. `sh run.sh evidence` verifies the committed evidence manifest and source hashes without rewriting evidence. `sh run.sh verify` runs the full deterministic evidence replay. `sh run.sh paper` builds the manuscript with `TEMPLATE_ROOT` pointing at the pinned Template checkout whose Git tree is `30248e8722ff73227b3c090829a57e913ef517f6`; the wrapper verifies the renderer tree, checks evidence, regenerates `data/measurements.json` and figures, renders PDF and HTML, validates outputs and writes the portable offline edition and receipt.

## Evidence map

| File | Role | Scope |
|:---|:---|:---|
| `evidence/analysis.json` | Committed evidence file verified by `sh run.sh evidence` | Local pilot scope |
| `evidence/bkt-eval-results.json` | Committed evidence file verified by `sh run.sh evidence` | Local pilot scope |
| `evidence/protocol.json` | Committed evidence file verified by `sh run.sh evidence` | Local pilot scope |
| `evidence/report.md` | Committed evidence file verified by `sh run.sh evidence` | Local pilot scope |
| `evidence/sample-trace.json` | Committed evidence file verified by `sh run.sh evidence` | Local pilot scope |
| `evidence/simulation-results.json` | Committed evidence file verified by `sh run.sh evidence` | Local pilot scope |
| `evidence/manifest.json` | SHA-256 digests of evidence and study code files | Committed evidence identity |

: Evidence map from reported claims to local records and scope. {#tbl:evidence-map}

The historical pilot receipt is `verification.json` (schema `gnn-research-study-verification/v1`), with logs and test inventory under `verification/`. The paper receipt is `paper/receipt.json`; tracked manuscript artifacts are `paper/gnn-domain-tutoring.pdf` and `.html`. Every numerical statement traces to `data/measurements.json` and `data/claim_ledger.json`, generated deterministically from committed evidence and validated by the Template evidence registry. Software and data provenance follow citation and FAIR-data practice [@smith2016software; @wilkinson2016fair; @morris2019simulation].

This is a public research preprint: the version DOI is
[10.5281/zenodo.25580569](https://doi.org/10.5281/zenodo.25580569), the concept DOI is
[10.5281/zenodo.25580568](https://doi.org/10.5281/zenodo.25580568), the source release is
[v2026.12.23](https://github.com/ActiveInferenceInstitute/gnn-domain-tutoring/releases/tag/v2026.12.23),
and no peer review is implied. All findings remain bounded by the pilot protocol, limitations and release boundary in `docs/review.md`.
