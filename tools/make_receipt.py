#!/usr/bin/env python3
"""Assemble the local Study 11 verification receipt and package checksums."""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import platform
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_TESTS = 9


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    # Record the interpreter that runs this tool; run it with the interpreter that
    # produced verification/*.log. run.sh refuses anything older than 3.14, so a
    # receipt naming an older interpreter could not have come from these commands.
    if sys.version_info < (3, 14):
        raise SystemExit("Use Python 3.14 or 3.15, the interpreters run.sh accepts")
    python_version = platform.python_version()
    python_prefix = f"PYTHON=python{sys.version_info.major}.{sys.version_info.minor}"
    check_log = ROOT / "verification" / "check.log"
    replay_log = ROOT / "verification" / "replay.log"
    study_log = ROOT / "verification" / "study.log"
    check_text = check_log.read_text(encoding="utf-8")
    match = re.search(r"^Ran (\d+) tests in ", check_text, re.M)
    if not match or int(match.group(1)) != EXPECTED_TESTS or "\nOK\n" not in check_text:
        raise SystemExit("check.log is not a passing 9-test run")
    if "skipped" in check_text.lower():
        raise SystemExit("check.log contains a skip")
    test_rows = []
    for line in check_text.splitlines():
        parsed = re.match(r"^(test\w+) \(([^)]+)\) \.\.\. ok$", line)
        if parsed:
            test_rows.append(
                {"short_name": parsed.group(1), "module_test": parsed.group(2), "result": "pass"}
            )
    if len(test_rows) != EXPECTED_TESTS:
        raise SystemExit(f"Parsed {len(test_rows)} test lines, expected {EXPECTED_TESTS}")
    test_index = ROOT / "verification" / "test-index.csv"
    with test_index.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["short_name", "module_test", "result"])
        writer.writeheader()
        writer.writerows(test_rows)

    replay_text = replay_log.read_text(encoding="utf-8")
    replay_end = replay_text.find("real ")
    if replay_end < 0:
        raise SystemExit("replay.log lacks timing footer")
    replay = json.loads(replay_text[:replay_end].strip())
    if not (
        replay.get("ok") is True
        and replay.get("replayed_files") == 6
        and replay.get("evidence_files_checked") == 6
    ):
        raise SystemExit("replay.log is not a successful 6-file replay")

    manifest_path = ROOT / "evidence" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest_sha = sha(manifest_path)
    if manifest_sha != replay["manifest_sha256"]:
        raise SystemExit("Evidence manifest does not match replay receipt")
    for relative, expected in manifest["evidence_files"].items():
        if sha(ROOT / "evidence" / relative) != expected["sha256"]:
            raise SystemExit(f"Evidence file changed: {relative}")
    for name, expected in manifest["code_files"].items():
        if sha(ROOT / "tutoring_study" / name) != expected:
            raise SystemExit(f"Code file changed: {name}")

    protocol = json.loads((ROOT / "evidence" / "protocol.json").read_text(encoding="utf-8"))
    analysis = json.loads((ROOT / "evidence" / "analysis.json").read_text(encoding="utf-8"))
    code_files = {}
    for folder in ("tutoring_study", "tests", "tools"):
        for path in sorted((ROOT / folder).glob("*.py")):
            code_files[f"{folder}/{path.name}"] = sha(path)
    code_files["run.sh"] = sha(ROOT / "run.sh")
    verification = {
        "schema": "gnn-research-study-verification/v1",
        "name": ROOT.name,
        "id": "11",
        "research_rank": 11,
        "stage": "exploratory-local-pilot",
        "verified_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "python": python_version,
        "test_runs": {
            f"Python {python_version}": {
                "tests": EXPECTED_TESTS,
                "skipped": 0,
                "status": "pass",
                "command": f"{python_prefix} sh run.sh check",
                "log": "verification/check.log",
                "log_sha256": sha(check_log),
                "test_index": "verification/test-index.csv",
                "test_index_sha256": sha(test_index),
            }
        },
        "data": {
            "source": "pinned in-code synthetic learner streams and simulation seeds",
            "learners": 256,
            "train_learners": 128,
            "eval_learners": 128,
            "simulation_learners": 256,
            "seed_bases": {
                "response": protocol["response_benchmark"]["seed_base"],
                "simulation": protocol["tutoring_simulation"]["seed_base"],
            },
        },
        "code_files_sha256": code_files,
        "evidence": {
            "manifest": "evidence/manifest.json",
            "manifest_sha256": manifest_sha,
            "files_sha256": {
                relative: expected["sha256"]
                for relative, expected in manifest["evidence_files"].items()
            },
            "replay": {
                "ok": replay["ok"],
                "evidence_files_checked": replay["evidence_files_checked"],
                "replayed_files": replay["replayed_files"],
                "command": f"{python_prefix} sh run.sh verify",
                "log": "verification/replay.log",
                "log_sha256": sha(replay_log),
            },
            "study_run_log": "verification/study.log",
            "study_run_log_sha256": sha(study_log),
        },
        "verification_logs_sha256": {
            "verification/check.log": sha(check_log),
            "verification/replay.log": sha(replay_log),
            "verification/study.log": sha(study_log),
            "verification/test-index.csv": sha(test_index),
        },
        "gate_checks": analysis["gate_checks"],
        "results": {
            "fits": analysis["fits"],
            "response_benchmark": analysis["response_benchmark"],
            "tutoring_simulation": analysis["tutoring_simulation"],
        },
        "promotion_gate": {
            "local_learner_disjoint_split": True,
            "local_mastery_baseline_same_stream": True,
            "local_equal_teaching_time_simulation": True,
            "local_forgetting_removed": True,
            "local_synthetic_gate_satisfied": True,
            "empirical_tutoring_claims": "out_of_scope",
            "original_program_entry_modified": False,
        },
        "release": {
            "state": "local exploratory candidate, unreleased",
            "remote_actions": "none",
            "public_release": False,
            "merged": False,
            "uploaded": False,
        },
    }
    (ROOT / "verification.json").write_text(
        json.dumps(verification, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )

    rows = []
    for path in sorted(ROOT.rglob("*")):
        if path.is_file() and path.name != "SHA256SUMS" and "__pycache__" not in path.parts:
            rows.append(f"{sha(path)}  {path.relative_to(ROOT).as_posix()}\n")
    (ROOT / "SHA256SUMS").write_text("".join(rows), encoding="utf-8")
    print(f"Wrote verification.json and SHA256SUMS ({len(rows)} files)")


if __name__ == "__main__":
    main()
