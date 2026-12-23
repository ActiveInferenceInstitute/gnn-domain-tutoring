"""Rebuild data/measurements.json deterministically from committed evidence."""
from __future__ import annotations
import hashlib, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"
FILES = ['analysis.json', 'protocol.json', 'bkt-eval-results.json', 'sample-trace.json', 'simulation-results.json']
def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()
def main() -> None:
    payload = {
        "study": 11,
        "title": 'Tutoring and curriculum design',
        "derived": {"rank": 11, "tests": sum(1 for _ in (ROOT / "tests").glob("test_*.py"))},
        "evidence_manifest_sha256": sha(EVIDENCE / "manifest.json"),
        "evidence_files_sha256": {name: sha(EVIDENCE / name) for name in FILES},
        "evidence": {name: json.loads((EVIDENCE / name).read_text(encoding="utf-8")) for name in FILES},
    }
    (ROOT / "data").mkdir(parents=True, exist_ok=True)
    (ROOT / "data" / "measurements.json").write_text(json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
if __name__ == "__main__":
    main()
