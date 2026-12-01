"""Archive the four existing hash-pinned V2 packages as portable WSL snapshots."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from reactor_pipeline import v2_students  # noqa: E402


def copy(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / source, target)


def main():
    archive_dir = HERE / "archives"
    archive_dir.mkdir(exist_ok=True)
    results = []
    for index in range(1, 5):
        owner = f"ogrenci_0{index}"
        package_id = f"v2_{owner}_beavrs_v2_pilot_scope_v1"
        original = ROOT / "student_packages/mcai_stage_512_v1" / package_id
        v2_students.verify_package(original, require_approval=True)
        with tempfile.TemporaryDirectory(prefix="mcai_bundle_") as temp:
            student = Path(temp) / "student"
            for name in ("environment.yml", "student_setup.md",
                         "scripts/v2_student_production.py", "scripts/v2_transfer.py",
                         "configs/beavrs_derived_3d_reference.json",
                         "configs/v2_parameter_space_pilot_scope_v1.json",
                         "configs/v2_parameter_space_pilot_scope_v1.json.approval.json",
                         "configs/v2_calculation_profile_mcai512_80k_48h_research_v1.json",
                         "configs/v2_calculation_profile_mcai512_80k_48h_research_v1.json.approval.json"):
                copy(name, student / name)
            copy("research/mcai_stage_512_v1/resume_checked.py",
                 student / "research/mcai_stage_512_v1/resume_checked.py")
            shutil.copytree(ROOT / "src/reactor_pipeline", student / "src/reactor_pipeline",
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            rel = original.relative_to(ROOT)
            shutil.copytree(original, student / rel,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            archive = archive_dir / f"mcai_stage_512_{owner}.zip"
            with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as output:
                for path in sorted(student.rglob("*")):
                    if path.is_file():
                        output.write(path, path.relative_to(student.parent).as_posix())
            # Clean extraction and verification use the snapshot's own code.
            with tempfile.TemporaryDirectory(prefix="mcai_extract_") as extracted:
                with zipfile.ZipFile(archive) as source:
                    for item in source.infolist():
                        parts = Path(item.filename).parts
                        if item.is_dir() or not parts or parts[0] != "student" or ".." in parts:
                            raise ValueError("Unsafe ZIP member")
                        target = Path(extracted) / item.filename
                        target.parent.mkdir(parents=True, exist_ok=True)
                        with source.open(item) as inp, target.open("xb") as out:
                            shutil.copyfileobj(inp, out)
                local = Path(extracted) / "student"
                command = [sys.executable, str(local / "scripts/v2_student_production.py"),
                           "verify", str(local / rel)]
                subprocess.run(command, cwd=local, check=True, capture_output=True, text=True)
                command[2] = "preflight"
                checked = subprocess.run(command, cwd=local, check=True,
                                         capture_output=True, text=True)
                result = json.loads(checked.stdout)
                if len(result["cases"]) != 128 or result["transport_started"] is not False:
                    raise ValueError("Clean-extracted preflight did not cover 128 cases")
            digest = hashlib.sha256(archive.read_bytes()).hexdigest()
            results.append({"owner": owner, "zip": str(archive), "bytes": archive.stat().st_size,
                            "sha256": digest, "clean_extract_verify": "passed",
                            "clean_extract_preflight": "passed"})
    (HERE / "archive_report.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, ensure_ascii=False))


if __name__ == "__main__":
    main()
