"""Synthetic response streams, BKT/mastery predictors and tutoring simulation."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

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
    RESPONSE_SEED_BASE,
    RETENTION_GAP,
    SIM_LEARNERS,
    SIM_SEED_BASE,
    SKILL2_BASE,
    SKILL2_NOISE,
    SKILL2_TRANSFER,
    SLIP,
    TEACH_GAIN_SKILL1,
    TEACH_GAIN_SKILL2,
    TEACH_GAIN_SKILL2_CONFUSED,
    TOTAL_SESSIONS,
    TRIALS_PER_SKILL,
    WARMUP_TRIALS,
)


@dataclass(frozen=True)
class LearnerStream:
    learner_id: int
    seed: int
    confused: bool
    responses: tuple[tuple[int, int], ...]  # (skill, correct 0/1), time-ordered


@dataclass(frozen=True)
class SimLearner:
    learner_id: int
    seed: int
    confused: bool
    initial_m1: float
    initial_m2: float
    test_results: dict[tuple[int, int], int]  # (skill, attempt 0/1) -> 0/1


def generate_stream(learner_id: int, seed: int) -> LearnerStream:
    rng = random.Random(seed)
    confused = rng.random() < CONFUSED_PROBABILITY
    m1 = rng.uniform(*INIT_RANGE)
    m2 = max(
        0.05,
        min(0.95, SKILL2_BASE + SKILL2_TRANSFER * m1 + rng.uniform(-SKILL2_NOISE, SKILL2_NOISE)),
    )
    responses: list[tuple[int, int]] = []
    for skill, initial in ((1, m1), (2, m2)):
        mastered = rng.random() < initial
        for _ in range(TRIALS_PER_SKILL):
            if mastered:
                p_correct = 1.0 - SLIP
            else:
                p_correct = GUESS_CONFUSED_SKILL2 if (confused and skill == 2) else GUESS
            correct = int(rng.random() < p_correct)
            responses.append((skill, correct))
            if not mastered:
                learn = (
                    LEARN_SKILL1
                    if skill == 1
                    else (LEARN_SKILL2_CONFUSED if confused else LEARN_SKILL2)
                )
                if rng.random() < learn:
                    mastered = True
            elif rng.random() < FORGET:
                mastered = False
    return LearnerStream(learner_id, seed, confused, tuple(responses))


def generate_streams(count: int, seed_base: int = RESPONSE_SEED_BASE) -> list[LearnerStream]:
    return [generate_stream(i, seed_base + i) for i in range(count)]


def split_streams(streams: list[LearnerStream]) -> tuple[list[LearnerStream], list[LearnerStream]]:
    train = [s for s in streams if s.learner_id < 128]
    evaluation = [s for s in streams if s.learner_id >= 128]
    if {s.learner_id for s in train} & {s.learner_id for s in evaluation}:
        raise AssertionError("Learner split leaked")
    return train, evaluation


def skill_sequence(stream: LearnerStream, skill: int) -> list[int]:
    return [correct for s, correct in stream.responses if s == skill]


def bkt_predictive_log_loss(sequence: list[int], params: tuple[float, float, float, float]) -> float:
    """Negative log likelihood of one response sequence under fitted BKT."""
    p_init, p_transit, p_guess, p_slip = params
    p_mastered = p_init
    total = 0.0
    for response in sequence:
        p_correct = p_mastered * (1.0 - p_slip) + (1.0 - p_mastered) * p_guess
        p_correct = max(1e-9, min(1.0 - 1e-9, p_correct))
        total -= math.log(p_correct if response else (1.0 - p_correct))
        if response:
            posterior = p_mastered * (1.0 - p_slip) / p_correct
        else:
            posterior = p_mastered * p_slip / max(1e-9, 1.0 - p_correct)
        p_mastered = posterior * (1.0 - p_transit) + (1.0 - posterior) * p_transit
    return total


def fit_bkt(train: list[LearnerStream], skill: int) -> tuple[dict[str, float], float]:
    best_params = None
    best_loss = float("inf")
    sequences = [skill_sequence(stream, skill) for stream in train]
    for p_init in BKT_INIT_GRID:
        for p_transit in BKT_TRANSIT_GRID:
            for p_guess in BKT_GUESS_GRID:
                for p_slip in BKT_SLIP_GRID:
                    params = (p_init, p_transit, p_guess, p_slip)
                    loss = sum(bkt_predictive_log_loss(seq, params) for seq in sequences)
                    if loss < best_loss - 1e-12:
                        best_loss = loss
                        best_params = params
    assert best_params is not None
    names = ("p_init", "p_transit", "p_guess", "p_slip")
    return dict(zip(names, best_params)), best_loss


def bkt_eval_loss(sequence: list[int], params: tuple[float, float, float, float]) -> float:
    """Future-response log loss on trials after WARMUP_TRIALS for one skill."""
    p_init, p_transit, p_guess, p_slip = params
    p_mastered = p_init
    total = 0.0
    for index, response in enumerate(sequence):
        p_correct = max(
            1e-9,
            min(
                1.0 - 1e-9,
                p_mastered * (1.0 - p_slip) + (1.0 - p_mastered) * p_guess,
            ),
        )
        if index >= WARMUP_TRIALS:
            total -= math.log(p_correct if response else (1.0 - p_correct))
        if response:
            posterior = p_mastered * (1.0 - p_slip) / p_correct
        else:
            posterior = p_mastered * p_slip / max(1e-9, 1.0 - p_correct)
        p_mastered = posterior * (1.0 - p_transit) + (1.0 - posterior) * p_transit
    return total


def mastery_eval_loss(sequence: list[int]) -> float:
    """Rolling-window mastery baseline on the same sequence."""
    history: list[int] = []
    total = 0.0
    for index, response in enumerate(sequence):
        window = history[-MASTERY_WINDOW:]
        probability = (sum(window) + 1.0) / (len(window) + 2.0)
        probability = max(0.02, min(0.98, probability))
        if index >= WARMUP_TRIALS:
            total -= math.log(probability if response else (1.0 - probability))
        history.append(response)
    return total


def evaluate_response_benchmark(
    train: list[LearnerStream], evaluation: list[LearnerStream], *,
    replay_matches: list[bool] | None = None,
) -> tuple[dict[int, dict[str, float]], list[dict]]:
    fits: dict[int, dict[str, float]] = {}
    params_by_skill: dict[int, tuple[float, float, float, float]] = {}
    for skill in (1, 2):
        fitted, train_loss = fit_bkt(train, skill)
        fitted["train_nll"] = train_loss
        fits[skill] = fitted
        params_by_skill[skill] = tuple(
            fitted[name] for name in ("p_init", "p_transit", "p_guess", "p_slip")
        )
    rows = []
    for stream in evaluation:
        bkt_total = 0.0
        mastery_total = 0.0
        for skill in (1, 2):
            seq = skill_sequence(stream, skill)
            # Both predictors replay the identical observed response stream.
            original = tuple(seq)
            bkt_total += bkt_eval_loss(seq, params_by_skill[skill])
            same_input = tuple(seq) == original and len(seq) == TRIALS_PER_SKILL
            mastery_total += mastery_eval_loss(seq)
            if replay_matches is not None:
                replay_matches.append(same_input and tuple(seq) == original)
        rows.append(
            {
                "learner_id": stream.learner_id,
                "seed": stream.seed,
                "confused": int(stream.confused),
                "bkt_log_loss": round(bkt_total, 9),
                "mastery_log_loss": round(mastery_total, 9),
                "mastery_minus_bkt": round(mastery_total - bkt_total, 9),
                "predictions": 2 * (TRIALS_PER_SKILL - WARMUP_TRIALS),
            }
        )
    return fits, rows


def generate_sim_learner(learner_id: int) -> SimLearner:
    seed = SIM_SEED_BASE + learner_id
    rng = random.Random(seed)
    confused = rng.random() < CONFUSED_PROBABILITY
    m1 = rng.uniform(*INIT_RANGE)
    m2 = max(
        0.05,
        min(0.95, SKILL2_BASE + SKILL2_TRANSFER * m1 + rng.uniform(-SKILL2_NOISE, SKILL2_NOISE)),
    )
    test_results: dict[tuple[int, int], int] = {}
    for skill, m in ((1, m1), (2, m2)):
        guess = (
            ADAPTIVE_TEST_GUESS_CONFUSED_SKILL2
            if (confused and skill == 2)
            else ADAPTIVE_TEST_GUESS
        )
        p_correct = m * (1.0 - ADAPTIVE_TEST_SLIP) + (1.0 - m) * guess
        for attempt in (0, 1):
            test_results[(skill, attempt)] = int(rng.random() < p_correct)
    return SimLearner(learner_id, seed, confused, m1, m2, test_results)


def generate_sim_learners(count: int = SIM_LEARNERS) -> list[SimLearner]:
    return [generate_sim_learner(i) for i in range(count)]


def _teach_gain(learner: SimLearner, skill: int) -> float:
    if skill == 1:
        return TEACH_GAIN_SKILL1
    return TEACH_GAIN_SKILL2_CONFUSED if learner.confused else TEACH_GAIN_SKILL2


def _expected_retention_score(learner: SimLearner, m1: float, m2: float) -> float:
    guess2 = GUESS_CONFUSED_SKILL2 if learner.confused else GUESS
    score1 = m1 * (1.0 - SLIP) + (1.0 - m1) * GUESS
    score2 = m2 * (1.0 - SLIP) + (1.0 - m2) * guess2
    return 0.5 * (score1 + score2)


@dataclass
class ActionRecord:
    actions: list[tuple[str, int]]
    m1: float
    m2: float
    teaching_sessions: int
    test_sessions: int
    wait_sessions: int
    mastery_before_gap: tuple[float, float]


def run_policy_on_learner(learner: SimLearner, policy: str) -> ActionRecord:
    m1, m2 = learner.initial_m1, learner.initial_m2
    actions: list[tuple[str, int]] = []
    teaching = test = wait = 0

    def teach(skill: int) -> None:
        nonlocal m1, m2, teaching
        gain = _teach_gain(learner, skill)
        if skill == 1:
            m1 += gain * (1.0 - m1)
        else:
            m2 += gain * (1.0 - m2)
        teaching += 1
        actions.append(("teach", skill))

    if policy == "wait":
        actions.extend([("wait", 0)] * TOTAL_SESSIONS)
        wait = TOTAL_SESSIONS
    elif policy == "teach_fixed":
        for i in range(8):
            teach(1 if i % 2 == 0 else 2)
        actions.extend([("wait", 0)] * (TOTAL_SESSIONS - 8))
        wait = TOTAL_SESSIONS - 8
    elif policy == "test_teach_adaptive":
        test_scores = {1: [], 2: []}
        for skill in (1, 2):
            for attempt in (0, 1):
                test_scores[skill].append(learner.test_results[(skill, attempt)])
                test += 1
                actions.append(("test", skill))
        estimates = {
            skill: (sum(test_scores[skill]) + 1.0) / (len(test_scores[skill]) + 2.0)
            for skill in (1, 2)
        }
        for _ in range(8):
            skill = 1 if estimates[1] <= estimates[2] else 2
            teach(skill)
            estimates[skill] += ADAPTIVE_MODEL_GAIN * (1.0 - estimates[skill])
    else:
        raise ValueError(f"Unknown policy {policy}")

    # Retention gap: forgetting deliberately removed, so state is unchanged.
    mastery_before_gap = (m1, m2)
    for _ in range(RETENTION_GAP):
        actions.append(("gap", 0))
    return ActionRecord(actions, m1, m2, teaching, test, wait, mastery_before_gap)


def simulate_tutoring(
    learners: list[SimLearner], *, stable_gaps: list[bool] | None = None,
) -> list[dict]:
    rows = []
    for learner in learners:
        for policy in ("wait", "teach_fixed", "test_teach_adaptive"):
            record = run_policy_on_learner(learner, policy)
            if stable_gaps is not None:
                stable_gaps.append(
                    record.mastery_before_gap == (record.m1, record.m2)
                    and record.actions[TOTAL_SESSIONS:] == [("gap", 0)] * RETENTION_GAP
                )
            initial = 0.5 * (learner.initial_m1 + learner.initial_m2)
            retained = 0.5 * (record.m1 + record.m2)
            rows.append(
                {
                    "learner_id": learner.learner_id,
                    "policy": policy,
                    "confused": int(learner.confused),
                    "initial_mastery": round(initial, 9),
                    "retained_mastery": round(retained, 9),
                    "retention_gain": round(retained - initial, 9),
                    "skill1_mastery": round(record.m1, 9),
                    "skill2_mastery": round(record.m2, 9),
                    "expected_retention_score": round(
                        _expected_retention_score(learner, record.m1, record.m2), 9
                    ),
                    "teaching_sessions": record.teaching_sessions,
                    "test_sessions": record.test_sessions,
                    "wait_sessions": record.wait_sessions,
                    "total_sessions": record.teaching_sessions
                    + record.test_sessions
                    + record.wait_sessions,
                }
            )
    return rows
