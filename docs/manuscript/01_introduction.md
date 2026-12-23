# Introduction

Release a prerequisite graph and a trace of why each item was selected. Logged choices cannot identify the effect of tutoring actions absent from the records. Reserve causal claims for controlled evaluation.

This paper reports **Tutoring and curriculum design** in the GNN program's Shared understanding track at stage `Extend`. The motivating question is: **Should a tutor teach, test or wait?** The study tests the comparison "Compare Bayesian knowledge tracing and a mastery rule on future response log loss using learner-held-out sequences. In simulation compare delayed retention under equal teaching time. Remove forgetting." in a bounded local design.

**Research questions and contributions.** The pilot builds: - **Learner-disjoint response benchmark:** 256 synthetic learners (128 train,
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
  It retains all local evidence and reports limitations and release boundaries explicitly.

## Relation to prior work

The study is anchored in the sources recorded with the proposal @anchor11x1; @anchor11x2 and follows simulation-study, preregistration, FAIR-data and software-citation practice [@morris2019simulation; @nosek2018preregistration; @gnnsoftware; @ontologyvfive; @fepsoftware]. These sources provide domain context and methodological discipline; they do not validate the synthetic pilot or imply field performance.

## Design at a glance

The study design is summarized in [@fig:design].

| Element | Choice |
|:---|:---|
| Question | Should a tutor teach, test or wait? |
| Field / program | Education / Shared understanding |
| Mechanism | Infer mastery, forgetting and misconceptions from answers, latency if available and hints. Offer a probe, explanation, practice or delayed review. Prefer retained learning per learner-minute. |
| Comparison | Compare Bayesian knowledge tracing and a mastery rule on future response log loss using learner-held-out sequences. In simulation compare delayed retention under equal teaching time. Remove forgetting. |
| Data | Versioned ASSISTments response, problem-skill and hint records with learner-level linkage. Include latency only where its definition and completeness are documented. |

The remainder describes the protocol and methods (Section 2), reports the committed results (Section 3), discusses validity boundaries and next tests (Section 4), and records reproduction and claim provenance (Section 5).
