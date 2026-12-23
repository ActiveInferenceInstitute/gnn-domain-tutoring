import math
import unittest

from tutoring_study.config import (
    N_EVAL,
    N_LEARNERS,
    N_TRAIN,
    RETENTION_GAP,
    TEACH_SESSIONS,
    TOTAL_SESSIONS,
    TRIALS_PER_SKILL,
    WARMUP_TRIALS,
)
from tutoring_study.core import (
    bkt_eval_loss,
    bkt_predictive_log_loss,
    evaluate_response_benchmark,
    fit_bkt,
    generate_sim_learners,
    generate_stream,
    generate_streams,
    mastery_eval_loss,
    run_policy_on_learner,
    simulate_tutoring,
    skill_sequence,
    split_streams,
)


class TutoringCoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.streams = generate_streams(N_LEARNERS)
        cls.train, cls.evaluation = split_streams(cls.streams)

    def test_generation_and_learner_disjoint_split(self):
        self.assertEqual(len(self.streams), N_LEARNERS)
        self.assertEqual(len(self.train), N_TRAIN)
        self.assertEqual(len(self.evaluation), N_EVAL)
        train_ids = {s.learner_id for s in self.train}
        eval_ids = {s.learner_id for s in self.evaluation}
        self.assertFalse(train_ids & eval_ids)
        self.assertEqual(len(train_ids | eval_ids), N_LEARNERS)
        for stream in self.streams:
            self.assertEqual(len(stream.responses), 2 * TRIALS_PER_SKILL)
            self.assertEqual([s for s, _ in stream.responses[:TRIALS_PER_SKILL]], [1] * TRIALS_PER_SKILL)
            self.assertEqual([s for s, _ in stream.responses[TRIALS_PER_SKILL:]], [2] * TRIALS_PER_SKILL)
            self.assertTrue(all(c in (0, 1) for _, c in stream.responses))

    def test_generation_deterministic(self):
        self.assertEqual(generate_stream(7, 11007), generate_stream(7, 11007))
        self.assertEqual(generate_stream(7, 11007).responses, generate_stream(7, 11007).responses)

    def test_skill_sequence_and_predictors_replay_same_stream(self):
        stream = self.evaluation[0]
        seq1 = skill_sequence(stream, 1)
        seq2 = skill_sequence(stream, 2)
        self.assertEqual(len(seq1), TRIALS_PER_SKILL)
        self.assertEqual(len(seq2), TRIALS_PER_SKILL)
        bkt = bkt_eval_loss(seq1, (0.4, 0.2, 0.2, 0.1))
        mastery = mastery_eval_loss(seq1)
        self.assertTrue(math.isfinite(bkt))
        self.assertTrue(math.isfinite(mastery))
        # Replaying the same stream twice is deterministic.
        self.assertEqual(bkt, bkt_eval_loss(seq1, (0.4, 0.2, 0.2, 0.1)))
        self.assertEqual(mastery, mastery_eval_loss(seq1))

    def test_bkt_fit_is_deterministic_and_finite(self):
        fit_a, loss_a = fit_bkt(self.train, 1)
        fit_b, loss_b = fit_bkt(self.train, 1)
        self.assertEqual(fit_a, fit_b)
        self.assertEqual(loss_a, loss_b)
        self.assertTrue(math.isfinite(loss_a) and loss_a > 0)
        self.assertEqual(set(fit_a), {"p_init", "p_transit", "p_guess", "p_slip"})
        self.assertEqual(bkt_predictive_log_loss([], (0.4, 0.2, 0.2, 0.1)), 0.0)

    def test_response_benchmark_shape(self):
        fits, rows = evaluate_response_benchmark(self.train, self.evaluation)
        self.assertEqual(set(fits), {1, 2})
        self.assertEqual(len(rows), N_EVAL)
        for row in rows:
            self.assertEqual(row["predictions"], 2 * (TRIALS_PER_SKILL - WARMUP_TRIALS))
            self.assertTrue(math.isfinite(row["bkt_log_loss"]))
            self.assertTrue(math.isfinite(row["mastery_log_loss"]))
            self.assertAlmostEqual(row["mastery_minus_bkt"], row["mastery_log_loss"] - row["bkt_log_loss"], places=6)

    def test_simulation_action_budgets(self):
        learners = generate_sim_learners(8)
        for learner in learners:
            wait = run_policy_on_learner(learner, "wait")
            fixed = run_policy_on_learner(learner, "teach_fixed")
            adaptive = run_policy_on_learner(learner, "test_teach_adaptive")
            self.assertEqual((wait.teaching_sessions, wait.test_sessions, wait.wait_sessions), (0, 0, TOTAL_SESSIONS))
            self.assertEqual((fixed.teaching_sessions, fixed.test_sessions, fixed.wait_sessions), (TEACH_SESSIONS, 0, TOTAL_SESSIONS - TEACH_SESSIONS))
            self.assertEqual((adaptive.teaching_sessions, adaptive.test_sessions, adaptive.wait_sessions), (TEACH_SESSIONS, 4, 0))
            self.assertEqual(fixed.teaching_sessions, adaptive.teaching_sessions)
            self.assertEqual(fixed.teaching_sessions + fixed.test_sessions + fixed.wait_sessions, TOTAL_SESSIONS)
            self.assertEqual(adaptive.teaching_sessions + adaptive.test_sessions + adaptive.wait_sessions, TOTAL_SESSIONS)
            self.assertEqual(len(wait.actions), TOTAL_SESSIONS + RETENTION_GAP)
            self.assertEqual(wait.m1, learner.initial_m1)
            self.assertEqual(wait.m2, learner.initial_m2)
            self.assertGreaterEqual(adaptive.m1, learner.initial_m1)
            self.assertGreaterEqual(adaptive.m2, learner.initial_m2)
            with self.assertRaises(ValueError):
                run_policy_on_learner(learner, "unknown")

    def test_simulation_rows(self):
        rows = simulate_tutoring(generate_sim_learners(6))
        self.assertEqual(len(rows), 18)
        for row in rows:
            self.assertGreaterEqual(row["retained_mastery"], 0.0)
            self.assertLessEqual(row["retained_mastery"], 1.0)
            self.assertEqual(row["total_sessions"], TOTAL_SESSIONS)


if __name__ == "__main__":
    unittest.main()
