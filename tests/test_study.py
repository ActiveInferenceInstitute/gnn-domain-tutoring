import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tutoring_study import core, study

from tutoring_study.config import N_EVAL, N_LEARNERS, POLICIES, SIM_LEARNERS
from tutoring_study.study import (
    collect_protocol,
    generate_all,
    verify_existing,
)


class TutoringStudyTests(unittest.TestCase):
    def test_protocol_declares_synthetic_split_and_gate(self):
        protocol = collect_protocol()
        self.assertEqual(protocol["response_benchmark"]["learners"], N_LEARNERS)
        self.assertEqual(protocol["response_benchmark"]["train_learners"], 128)
        self.assertEqual(protocol["response_benchmark"]["evaluation_learners"], N_EVAL)
        self.assertEqual(protocol["tutoring_simulation"]["learners"], SIM_LEARNERS)
        self.assertTrue(protocol["tutoring_simulation"]["forgetting_removed"])
        self.assertIn("ASSISTments", " ".join(protocol["limitations"]))
        self.assertEqual(
            set(protocol["tutoring_simulation"]["policies"]), set(POLICIES)
        )

    def test_bkt_learning_transition_never_unlearns_mastered_state(self):
        sequence = [0, 0, 0, 0, 0]
        slow = (1.0, 0.05, 0.3, 0.1)
        fast = (1.0, 0.4, 0.3, 0.1)
        self.assertAlmostEqual(
            core.bkt_predictive_log_loss(sequence, slow),
            core.bkt_predictive_log_loss(sequence, fast),
        )
        self.assertAlmostEqual(
            core.bkt_eval_loss(sequence, slow),
            core.bkt_eval_loss(sequence, fast),
        )
        # With p_init=1 the learner is mastered throughout, so each response has
        # the same likelihood independent of the learning transition probability.
        expected = -len(sequence) * math.log(0.1)
        self.assertAlmostEqual(core.bkt_predictive_log_loss(sequence, slow), expected)

    def test_gate_rejects_changed_response_replay(self):
        score = core.bkt_eval_loss

        def mutate_sequence(sequence, params):
            result = score(sequence, params)
            sequence[0] = 1 - sequence[0]
            return result

        with patch.object(core, "bkt_eval_loss", mutate_sequence):
            gate = self.generate_gate()
        self.assertFalse(gate["same_response_stream_replayed"])
        self.assertFalse(gate["pilot_gate_satisfied"])

    def test_gate_rejects_changed_retention_state(self):
        run_policy = core.run_policy_on_learner

        def forget_in_gap(learner, policy):
            result = run_policy(learner, policy)
            result.m1 *= 0.9
            return result

        with patch.object(core, "run_policy_on_learner", forget_in_gap):
            gate = self.generate_gate()
        self.assertFalse(gate["forgetting_removed_in_retention_gap"])
        self.assertFalse(gate["pilot_gate_satisfied"])

    def test_gate_rejects_learner_overlap(self):
        split = study.split_streams

        def overlapping_split(streams):
            train, evaluation = split(streams)
            return train, [train[0], *evaluation[1:]]

        with patch.object(study, "split_streams", overlapping_split):
            gate = self.generate_gate()
        self.assertFalse(gate["learner_disjoint_split"])
        self.assertFalse(gate["pilot_gate_satisfied"])

    def generate_gate(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "evidence"
            generate_all(target)
            return json.loads((target / "analysis.json").read_text())["gate_checks"]

    def test_generate_evidence_and_replay_files(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "evidence"
            generate_all(target)
            for name in (
                "protocol.json",
                "bkt-eval-results.json",
                "simulation-results.json",
                "analysis.json",
                "report.md",
                "sample-trace.json",
                "manifest.json",
            ):
                self.assertTrue((target / name).is_file(), name)
            analysis = json.loads((target / "analysis.json").read_text())
            gate = analysis["gate_checks"]
            self.assertTrue(gate["pilot_gate_satisfied"])
            self.assertTrue(gate["learner_disjoint_split"])
            self.assertTrue(gate["equal_teaching_time_fixed_adaptive"])
            self.assertTrue(gate["equal_total_sessions_all_policies"])
            self.assertEqual(analysis["response_benchmark"]["n_eval_learners"], N_EVAL)
            for policy in POLICIES:
                self.assertEqual(analysis["tutoring_simulation"]["by_policy"][policy]["n"], SIM_LEARNERS)
            old = study.EVIDENCE_DIR
            try:
                study.EVIDENCE_DIR = target
                result = verify_existing()
                self.assertTrue(result["ok"])
                self.assertEqual(result["replayed_files"], 6)
            finally:
                study.EVIDENCE_DIR = old


if __name__ == "__main__":
    unittest.main()
