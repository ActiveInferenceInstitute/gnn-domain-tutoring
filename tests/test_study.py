import tempfile
import unittest

from tutoring_study.config import N_EVAL, N_LEARNERS, POLICIES, SIM_LEARNERS
from tutoring_study.study import (
    EVIDENCE_DIR,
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

    def test_generate_evidence_and_replay_files(self):
        with tempfile.TemporaryDirectory() as folder:
            target = __import__("pathlib").Path(folder) / "evidence"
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
            import json

            analysis = json.loads((target / "analysis.json").read_text())
            gate = analysis["gate_checks"]
            self.assertTrue(gate["pilot_gate_satisfied"])
            self.assertTrue(gate["learner_disjoint_split"])
            self.assertTrue(gate["equal_teaching_time_fixed_adaptive"])
            self.assertTrue(gate["equal_total_sessions_all_policies"])
            self.assertEqual(analysis["response_benchmark"]["n_eval_learners"], N_EVAL)
            for policy in POLICIES:
                self.assertEqual(analysis["tutoring_simulation"]["by_policy"][policy]["n"], SIM_LEARNERS)
            import os
            from tutoring_study import study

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
