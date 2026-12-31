"""Reproducible exploratory pilot for Study 11 (tutoring and curriculum).

Run from study directory:
    PYTHONPATH=. python3.13 -m tutoring_study.study run --out evidence
    PYTHONPATH=. python3.13 -m tutoring_study.study verify
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any

from .config import (
    ADAPTIVE_MODEL_GAIN,
    ADAPTIVE_TEST_GUESS,
    ADAPTIVE_TEST_GUESS_CONFUSED_SKILL2,
    ADAPTIVE_TEST_SLIP,
    BKT_GUESS_GRID,
    BKT_INIT_GRID,
    BKT_SLIP_GRID,
    BKT_TRANSIT_GRID,
    CONFUSED_PROBABILITY,
    FORGET,
    GUESS,
    GUESS_CONFUSED_SKILL2,
    INIT_RANGE,
    LEARN_SKILL1,
    LEARN_SKILL2,
    LEARN_SKILL2_CONFUSED,
    MASTERY_WINDOW,
    N_EVAL,
    N_LEARNERS,
    N_TRAIN,
    POLICIES,
    RESPONSE_SEED_BASE,
    RETENTION_GAP,
    SIM_LEARNERS,
    SIM_SEED_BASE,
    SKILL2_BASE,
    SKILL2_NOISE,
    SKILL2_TRANSFER,
    SLIP,
    T_CRIT_DF127,
    T_CRIT_DF255,
    TEACH_GAIN_SKILL1,
    TEACH_GAIN_SKILL2,
    TEACH_GAIN_SKILL2_CONFUSED,
    TEACH_SESSIONS,
    TOTAL_SESSIONS,
    TRIALS_PER_SKILL,
    WARMUP_TRIALS,
)
from .core import (
    LearnerStream,
    evaluate_response_benchmark,
    generate_sim_learners,
    generate_streams,
    run_policy_on_learner,
    simulate_tutoring,
    split_streams,
)

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_DIR = ROOT / "evidence"


def json_bytes(value: Any) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(json_bytes(value))


def collect_protocol() -> dict[str, Any]:
    return {
        "schema": "tutoring-pilot-protocol/v1",
        "study": "GNN Research Study 11: Tutoring and curriculum design",
        "date": "2026-12-22",
        "release_boundary": "Local exploratory synthetic pilot only. No remote writes, publication, merge or deposit. No tutoring effect or empirical learner claim.",
        "response_benchmark": {
            "learners": N_LEARNERS,
            "train_learners": N_TRAIN,
            "evaluation_learners": N_EVAL,
            "split": "learner-disjoint: learner_id 0..127 train, 128..255 held-out evaluation",
            "trials_per_skill": TRIALS_PER_SKILL,
            "skills": [1, 2],
            "time_order": "skill 1 trials followed by skill 2 trials in each learner stream; both predictors replay the identical response stream",
            "warmup_trials": WARMUP_TRIALS,
            "seed_base": RESPONSE_SEED_BASE,
            "generator": {
                "initial_mastery_range": list(INIT_RANGE),
                "skill2_base": SKILL2_BASE,
                "skill2_transfer": SKILL2_TRANSFER,
                "skill2_noise": SKILL2_NOISE,
                "confused_probability": CONFUSED_PROBABILITY,
                "learn_skill1": LEARN_SKILL1,
                "learn_skill2": LEARN_SKILL2,
                "learn_skill2_confused": LEARN_SKILL2_CONFUSED,
                "forget": FORGET,
                "slip": SLIP,
                "guess": GUESS,
                "guess_confused_skill2": GUESS_CONFUSED_SKILL2,
            },
            "bkt_fit_grid": {
                "p_init": list(BKT_INIT_GRID),
                "p_transit": list(BKT_TRANSIT_GRID),
                "p_guess": list(BKT_GUESS_GRID),
                "p_slip": list(BKT_SLIP_GRID),
            },
            "mastery_rule": {
                "window": MASTERY_WINDOW,
                "probability": "(correct_last_window + 1) / (window_n + 2), clipped [0.02, 0.98]",
            },
        },
        "tutoring_simulation": {
            "learners": SIM_LEARNERS,
            "seed_base": SIM_SEED_BASE,
            "total_sessions": TOTAL_SESSIONS,
            "teaching_sessions_fixed_and_adaptive": TEACH_SESSIONS,
            "retention_gap_sessions": RETENTION_GAP,
            "forgetting_removed": True,
            "teach_gain_skill1": TEACH_GAIN_SKILL1,
            "teach_gain_skill2": TEACH_GAIN_SKILL2,
            "teach_gain_skill2_confused": TEACH_GAIN_SKILL2_CONFUSED,
            "adaptive_model_gain": ADAPTIVE_MODEL_GAIN,
            "adaptive_test_slip": ADAPTIVE_TEST_SLIP,
            "adaptive_test_guess": ADAPTIVE_TEST_GUESS,
            "adaptive_test_guess_confused_skill2": ADAPTIVE_TEST_GUESS_CONFUSED_SKILL2,
            "policies": {
                "wait": "12 wait sessions, no teaching; baseline",
                "teach_fixed": "8 teaching sessions alternating skills 1/2 (4 each), then 4 wait sessions; total 12 sessions",
                "test_teach_adaptive": "4 tests (2 per skill), then 8 adaptive teaching sessions targeted to lower posterior-estimated mastery; total 12 sessions, teaching time 8 equal to teach_fixed",
            },
            "retention_measure": "retained_mastery = mean of final skill1/skill2 mastery after the no-forgetting gap; expected_retention_score = expected correctness on a mixed two-skill assessment",
        },
        "limitations": [
            "Synthetic learner streams and simulation; no versioned ASSISTments or other empirical learner records were used.",
            "Two skills and one confusable misconception only; response benchmark fits a two-state BKT without explicit misconception state.",
            "Tutoring action effects are modeled, not estimated from observational logs; causal tutoring claims remain out of scope.",
            "Retention gap has forgetting removed by design; no learner-level demographics or clustering beyond synthetic learner IDs.",
        ],
    }


def _summary_paired(
    rows: list[dict[str, Any]],
    left: str,
    right: str,
    metric: str,
    t_crit: float,
) -> dict[str, Any]:
    left_by = {row["learner_id"]: row[metric] for row in rows if row["policy"] == left}
    right_by = {row["learner_id"]: row[metric] for row in rows if row["policy"] == right}
    ids = sorted(set(left_by) & set(right_by))
    diffs = [left_by[i] - right_by[i] for i in ids]
    mean_diff = statistics.fmean(diffs)
    se = statistics.stdev(diffs) / math.sqrt(len(diffs))
    return {
        "left": left,
        "right": right,
        "metric": metric,
        "n": len(ids),
        "left_mean": round(statistics.fmean(left_by[i] for i in ids), 9),
        "right_mean": round(statistics.fmean(right_by[i] for i in ids), 9),
        "mean_difference_left_minus_right": round(mean_diff, 9),
        "se": round(se, 9),
        "ci95_low": round(mean_diff - t_crit * se, 9),
        "ci95_high": round(mean_diff + t_crit * se, 9),
        "learners_left_higher": sum(value > 1e-12 for value in diffs),
        "learners_left_lower": sum(value < -1e-12 for value in diffs),
        "learners_tied": sum(abs(value) <= 1e-12 for value in diffs),
    }


def summarize(
    fits: dict, bkt_rows: list[dict], sim_rows: list[dict], *,
    train: list[LearnerStream], evaluation: list[LearnerStream],
    replay_matches: list[bool], stable_gaps: list[bool],
) -> dict[str, Any]:
    bkt_mean = statistics.fmean(row["bkt_log_loss"] for row in bkt_rows)
    mastery_mean = statistics.fmean(row["mastery_log_loss"] for row in bkt_rows)
    diffs = [row["mastery_minus_bkt"] for row in bkt_rows]
    mean_diff = statistics.fmean(diffs)
    se = statistics.stdev(diffs) / math.sqrt(len(diffs))
    response_summary = {
        "n_eval_learners": len(bkt_rows),
        "predictions_per_learner": 2 * (TRIALS_PER_SKILL - WARMUP_TRIALS),
        "mean_bkt_log_loss": round(bkt_mean, 9),
        "mean_mastery_log_loss": round(mastery_mean, 9),
        "mean_mastery_minus_bkt": round(mean_diff, 9),
        "se": round(se, 9),
        "ci95_low": round(mean_diff - T_CRIT_DF127 * se, 9),
        "ci95_high": round(mean_diff + T_CRIT_DF127 * se, 9),
        "mastery_lower_than_bkt_learners": sum(value < -1e-12 for value in diffs),
        "mastery_higher_than_bkt_learners": sum(value > 1e-12 for value in diffs),
        "tied_learners": sum(abs(value) <= 1e-12 for value in diffs),
        "mean_bkt_per_prediction": round(bkt_mean / (2 * (TRIALS_PER_SKILL - WARMUP_TRIALS)), 9),
        "mean_mastery_per_prediction": round(mastery_mean / (2 * (TRIALS_PER_SKILL - WARMUP_TRIALS)), 9),
    }
    by_policy: dict[str, Any] = {}
    for policy in POLICIES:
        selected = [row for row in sim_rows if row["policy"] == policy]
        by_policy[policy] = {
            "n": len(selected),
            "mean_retained_mastery": round(statistics.fmean(row["retained_mastery"] for row in selected), 9),
            "mean_retention_gain": round(statistics.fmean(row["retention_gain"] for row in selected), 9),
            "mean_expected_retention_score": round(
                statistics.fmean(row["expected_retention_score"] for row in selected), 9
            ),
            "teaching_sessions_values": sorted({row["teaching_sessions"] for row in selected}),
            "test_sessions_values": sorted({row["test_sessions"] for row in selected}),
            "wait_sessions_values": sorted({row["wait_sessions"] for row in selected}),
            "total_sessions_values": sorted({row["total_sessions"] for row in selected}),
        }
    pairs = {}
    for left, right in (
        ("test_teach_adaptive", "teach_fixed"),
        ("test_teach_adaptive", "wait"),
        ("teach_fixed", "wait"),
    ):
        pairs[f"{left}_minus_{right}"] = {
            "retained_mastery": _summary_paired(sim_rows, left, right, "retained_mastery", T_CRIT_DF255),
            "expected_retention_score": _summary_paired(
                sim_rows, left, right, "expected_retention_score", T_CRIT_DF255
            ),
        }
    fixed = by_policy["teach_fixed"]
    adaptive = by_policy["test_teach_adaptive"]
    wait = by_policy["wait"]
    train_ids = {stream.learner_id for stream in train}
    eval_ids = {stream.learner_id for stream in evaluation}
    gate = {
        "learner_disjoint_split": train_ids.isdisjoint(eval_ids),
        "train_learners": len(train_ids),
        "eval_learners": len(eval_ids),
        "same_response_stream_replayed": (
            len(replay_matches) == 2 * N_EVAL and all(replay_matches)
        ),
        "bkt_fit_completed_for_two_skills": set(fits) == {1, 2} and all(
            math.isfinite(fit.get("train_nll", math.nan)) for fit in fits.values()
        ),
        "response_predictions_finite": all(
            math.isfinite(row["bkt_log_loss"]) and math.isfinite(row["mastery_log_loss"])
            for row in bkt_rows
        ),
        "equal_teaching_time_fixed_adaptive": fixed["teaching_sessions_values"] == [TEACH_SESSIONS]
        and adaptive["teaching_sessions_values"] == [TEACH_SESSIONS],
        "equal_total_sessions_all_policies": all(
            record["total_sessions_values"] == [TOTAL_SESSIONS] for record in by_policy.values()
        ),
        "wait_control_has_zero_teaching": wait["teaching_sessions_values"] == [0],
        "forgetting_removed_in_retention_gap": (
            len(stable_gaps) == SIM_LEARNERS * len(POLICIES) and all(stable_gaps)
        ),
    }
    gate["pilot_gate_satisfied"] = (
        len(train) == len(train_ids) == N_TRAIN
        and len(evaluation) == len(eval_ids) == len(bkt_rows) == N_EVAL
        and {row["learner_id"] for row in bkt_rows} == eval_ids
        and len(sim_rows) == SIM_LEARNERS * len(POLICIES)
        and all(
            record["n"] == SIM_LEARNERS
            and {row["learner_id"] for row in sim_rows if row["policy"] == policy}
            == set(range(SIM_LEARNERS))
            for policy, record in by_policy.items()
        )
        and all(value for value in gate.values() if isinstance(value, bool))
    )
    return {
        "schema": "tutoring-pilot-analysis/v1",
        "unit_of_analysis": {
            "response_benchmark": "held-out learner (128), paired BKT vs mastery log loss",
            "tutoring_simulation": "synthetic learner (256), paired policies under equal teaching time",
        },
        "fits": {str(skill): fits[skill] for skill in sorted(fits)},
        "response_benchmark": response_summary,
        "tutoring_simulation": {"by_policy": by_policy, "pairwise": pairs},
        "gate_checks": gate,
    }


def make_sample_trace(train: list, evaluation: list, sim_learners: list) -> dict[str, Any]:
    learner = evaluation[0]
    sim = sim_learners[0]
    policy_traces = {}
    for policy in POLICIES:
        record = run_policy_on_learner(sim, policy)
        policy_traces[policy] = {
            "actions": [{"action": name, "skill": skill} for name, skill in record.actions],
            "final_m1": round(record.m1, 9),
            "final_m2": round(record.m2, 9),
            "teaching_sessions": record.teaching_sessions,
            "test_sessions": record.test_sessions,
            "wait_sessions": record.wait_sessions,
        }
    return {
        "schema": "tutoring-sample-trace/v1",
        "evaluation_learner": {
            "learner_id": learner.learner_id,
            "seed": learner.seed,
            "confused": learner.confused,
            "responses": [{"skill": skill, "correct": correct} for skill, correct in learner.responses],
        },
        "simulation_learner": {
            "learner_id": sim.learner_id,
            "seed": sim.seed,
            "confused": sim.confused,
            "initial_m1": round(sim.initial_m1, 9),
            "initial_m2": round(sim.initial_m2, 9),
        },
        "policy_action_traces": policy_traces,
    }


def write_report(path: Path, analysis: dict[str, Any]) -> None:
    gate = analysis["gate_checks"]
    response = analysis["response_benchmark"]
    sim = analysis["tutoring_simulation"]
    lines = [
        "# Tutoring and curriculum design pilot",
        "",
        "Local exploratory synthetic pilot for GNN Research Study 11. No remote write or public release occurred.",
        "",
        "## Gate checks",
        "",
        f"- Learner-disjoint split: **{gate['learner_disjoint_split']}** ({gate['train_learners']} train / {gate['eval_learners']} held out).",
        f"- Same response stream replayed by BKT and mastery predictors: **{gate['same_response_stream_replayed']}**.",
        f"- BKT fit completed for both skills: **{gate['bkt_fit_completed_for_two_skills']}**; predictions finite: **{gate['response_predictions_finite']}**.",
        f"- Equal teaching time (8 sessions) for fixed and adaptive: **{gate['equal_teaching_time_fixed_adaptive']}**; all policies total 12 sessions: **{gate['equal_total_sessions_all_policies']}**.",
        f"- Wait control teaching sessions: **{gate['wait_control_has_zero_teaching']}**; forgetting removed in retention gap: **{gate['forgetting_removed_in_retention_gap']}**.",
        "",
        "## Learner-held-out response log loss (128 learners; 16 held-out predictions each)",
        "",
        "| Predictor | Mean log loss per learner | Per-prediction |",
        "|---|---:|---:|",
        f"| BKT (fitted on 128 train learners) | {response['mean_bkt_log_loss']:.4f} | {response['mean_bkt_per_prediction']:.4f} |",
        f"| Rolling mastery rule | {response['mean_mastery_log_loss']:.4f} | {response['mean_mastery_per_prediction']:.4f} |",
        "",
        f"Paired difference (mastery − BKT): **{response['mean_mastery_minus_bkt']:+.4f}** per learner, 95% t CI "
        f"[{response['ci95_low']:+.4f}, {response['ci95_high']:+.4f}]; mastery lower {response['mastery_lower_than_bkt_learners']}, "
        f"higher {response['mastery_higher_than_bkt_learners']}, tied {response['tied_learners']}.",
        "",
        "### Fitted BKT parameters",
        "",
        "| Skill | p_init | p_transit | p_guess | p_slip | Train NLL |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for skill in ("1", "2"):
        f = analysis["fits"][skill]
        lines.append(
            f"| {skill} | {f['p_init']} | {f['p_transit']} | {f['p_guess']} | {f['p_slip']} | {f['train_nll']:.3f} |"
        )
    lines.extend(
        [
            "",
            "## Synthetic tutoring simulation (256 learners; equal total 12 sessions; 8 teaching sessions for fixed/adaptive)",
            "",
            "| Policy | Teaching / test / wait | Retained mastery | Expected retention score |",
            "|---|---:|---:|---:|",
        ]
    )
    for policy in POLICIES:
        record = sim["by_policy"][policy]
        lines.append(
            f"| {policy} | {record['teaching_sessions_values'][0]} / {record['test_sessions_values'][0]} / "
            f"{record['wait_sessions_values'][0]} | {record['mean_retained_mastery']:.4f} | "
            f"{record['mean_expected_retention_score']:.4f} |"
        )
    lines.extend(
        [
            "",
            "### Paired retention differences (left minus right across 256 learners)",
            "",
            "| Pair | Metric | Left | Right | Difference | 95% t CI |",
            "|---|---|---:|---:|---:|---|",
        ]
    )
    for pair in ("test_teach_adaptive_minus_teach_fixed", "test_teach_adaptive_minus_wait", "teach_fixed_minus_wait"):
        for metric in ("retained_mastery", "expected_retention_score"):
            row = sim["pairwise"][pair][metric]
            lines.append(
                f"| {pair} | {metric} | {row['left_mean']:.4f} | {row['right_mean']:.4f} | "
                f"{row['mean_difference_left_minus_right']:+.4f} | [{row['ci95_low']:+.4f}, {row['ci95_high']:+.4f}] |"
            )
    lines.extend(
        [
            "",
            "## Interpretation boundary",
            "",
            "Learner streams, test outcomes and action effects are synthetic; no ASSISTments or other empirical learner records were used. "
            "The response benchmark fits a two-state BKT per skill without an explicit misconception state, so the generator's confusable-misconception "
            "stress is misspecified for BKT. Action effects are modeled, not identified from logs; causal tutoring claims require controlled action variation and delayed retention data.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def generate_all(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=False)
    streams = generate_streams(N_LEARNERS)
    train, evaluation = split_streams(streams)
    replay_matches: list[bool] = []
    stable_gaps: list[bool] = []
    fits, bkt_rows = evaluate_response_benchmark(train, evaluation, replay_matches=replay_matches)
    sim_learners = generate_sim_learners()
    sim_rows = simulate_tutoring(sim_learners, stable_gaps=stable_gaps)
    analysis = summarize(
        fits, bkt_rows, sim_rows, train=train, evaluation=evaluation,
        replay_matches=replay_matches, stable_gaps=stable_gaps,
    )
    trace = make_sample_trace(train, evaluation, sim_learners)
    protocol = collect_protocol()
    write_json(out_dir / "protocol.json", protocol)
    write_json(out_dir / "bkt-eval-results.json", bkt_rows)
    write_json(out_dir / "simulation-results.json", sim_rows)
    write_json(out_dir / "analysis.json", analysis)
    write_report(out_dir / "report.md", analysis)
    write_json(out_dir / "sample-trace.json", trace)
    manifest_files = {}
    for path in sorted(out_dir.rglob("*")):
        if path.is_file() and path.name != "manifest.json":
            manifest_files[path.relative_to(out_dir).as_posix()] = {
                "sha256": sha256_file(path),
                "bytes": path.stat().st_size,
            }
    code_files = {
        path.name: sha256_file(path) for path in sorted((ROOT / "tutoring_study").glob("*.py"))
    }
    write_json(
        out_dir / "manifest.json",
        {
            "schema": "tutoring-manifest/v1",
            "created_by": "tutoring_study.study",
            "evidence_files": manifest_files,
            "code_files": code_files,
        },
    )


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replay_code_hashes(directory: Path, manifest: dict) -> dict[str, str]:
    """Resolve current replay hashes without altering the DOI release manifest."""
    if directory != ROOT / "evidence":
        return manifest["code_files"]
    receipt = json.loads((ROOT / "replay.json").read_text(encoding="utf-8"))
    if receipt["manifest_sha256"] != sha256_file(directory / "manifest.json"):
        raise ValueError("Published manifest changed")
    if receipt["code_files"].keys() != manifest["code_files"].keys():
        raise ValueError("Replay code inventory changed")
    return receipt["code_files"]


def verify_existing() -> dict[str, Any]:
    existing = EVIDENCE_DIR
    if not existing.is_dir():
        raise ValueError("Evidence directory is missing; run the study first")
    protocol = json.loads((existing / "protocol.json").read_text(encoding="utf-8"))
    if protocol["response_benchmark"]["learners"] != N_LEARNERS:
        raise ValueError("Stored learner count differs")
    manifest = json.loads((existing / "manifest.json").read_text(encoding="utf-8"))
    for relative, expected in manifest["evidence_files"].items():
        if sha256_file(existing / relative) != expected["sha256"]:
            raise ValueError(f"Evidence file changed: {relative}")
    for name, digest in replay_code_hashes(existing, manifest).items():
        if sha256_file(ROOT / "tutoring_study" / name) != digest:
            raise ValueError(f"Code file changed: {name}")
    with tempfile.TemporaryDirectory(prefix="tutoring-replay-") as folder:
        replay_dir = Path(folder) / "evidence"
        generate_all(replay_dir)
        for relative in (
            "protocol.json",
            "bkt-eval-results.json",
            "simulation-results.json",
            "analysis.json",
            "report.md",
            "sample-trace.json",
        ):
            if (existing / relative).read_bytes() != (replay_dir / relative).read_bytes():
                raise ValueError(f"Replay mismatch: {relative}")
    return {
        "ok": True,
        "evidence_files_checked": len(manifest["evidence_files"]),
        "replayed_files": 6,
        "manifest_sha256": sha256_file(existing / "manifest.json"),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    run_parser = sub.add_parser("run", help="Generate evidence into a new output directory")
    run_parser.add_argument("--out", type=Path, default=EVIDENCE_DIR)
    sub.add_parser("verify", help="Verify hashes and deterministically replay all evidence")
    args = parser.parse_args()
    if args.command == "run":
        target = args.out.resolve()
        if target.exists():
            raise SystemExit(f"Refusing to overwrite existing evidence: {target}")
        generate_all(target)
        print(f"Wrote evidence to {target}")
    else:
        print(json.dumps(verify_existing(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
