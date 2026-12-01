"""Validate every recorded completed case, then use the existing V2 resume."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from reactor_pipeline import v2_dataset, v2_student_runner, v2_students  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("package")
    args = parser.parse_args()
    package = Path(args.package).resolve()
    info = v2_students.verify_package(package, require_approval=True)
    expected = info.get("resume_checked_sha256")
    if expected != v2_students.digest(Path(__file__)):
        raise ValueError("Resume integrity helper differs from approved package pin")
    current = v2_student_runner.status(package)
    if current["state"] not in ("failed", "stopped") or current.get("process_alive"):
        raise RuntimeError("Explicit resume is only available for idle failed/stopped groups")
    group = Path(current["group_dir"])
    manifest = json.loads((package / "manifest.json").read_text())
    completed = set(current["completed_experiments"])
    by_id = {case["experiment_id"]: case for case in manifest["experiments"]}
    if not completed <= set(by_id):
        raise ValueError("Unknown completed experiment")
    for experiment_id in completed:
        case = by_id[experiment_id]
        attempts = sorted((group / "experiments" / experiment_id).glob("attempt_*"))
        valid = []
        for attempt in attempts:
            status_path = attempt / "status.json"
            if not status_path.is_file():
                raise ValueError(f"Missing attempt status: {attempt}")
            status = json.loads(status_path.read_text())
            if status.get("state") == "completed":
                required = ("summary.json", "resolved_config.json", "fields.npz",
                            "openmc.log", "report.html", "model.xml")
                if any(not (attempt / name).is_file() for name in required):
                    raise ValueError(f"Incomplete completed attempt: {attempt}")
                item = v2_dataset._attempt(attempt, preview=True)
                if item["resolved"]["controls"] != case["controls"] or \
                   item["resolved"]["calculation"] != case["calculation"]:
                    raise ValueError(f"Completed attempt differs from manifest: {attempt}")
                valid.append(attempt)
        if len(valid) != 1:
            raise ValueError(f"Expected one valid completed attempt: {experiment_id}; got {len(valid)}")
    print(json.dumps({"validated_completed": len(completed), "remaining": len(by_id) - len(completed)}))
    print(json.dumps(v2_student_runner.resume(package), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
