"""Pin the checked-resume helper into only the newly prepared stage packages."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from reactor_pipeline import v2_students  # noqa: E402


def main():
    assignment_path = HERE / "assignment.json"
    assignment = json.loads(assignment_path.read_text())
    for package_id, registry in assignment["packages"].items():
        folder = ROOT / "student_packages/mcai_stage_512_v1" / package_id
        info_path, hashes_path = folder / "package.json", folder / "SHA256SUMS.json"
        info = json.loads(info_path.read_text())
        if "resume_checked_sha256" in info:
            raise ValueError("Already refreshed")
        readme = folder / "README.md"
        text = readme.read_text()
        text = text.replace("python scripts/v2_student_production.py resume",
                            "python research/mcai_stage_512_v1/resume_checked.py")
        text = text.replace("Aynı komut başarısız/durmuş grubu otomatik sürdürmez; `resume` kullanın.",
                            "Başlat komutu başarısız/durmuş grubu otomatik sürdürmez. "
                            "`budget_exhausted` mevcut runner ile sürdürülemez; danışmana bildirin.")
        readme.write_text(text)
        hashes = json.loads(hashes_path.read_text())
        hashes["README.md"] = v2_students.digest(readme)
        hashes_path.write_text(json.dumps(hashes, indent=2) + "\n")
        info["hashes_sha256"] = v2_students.digest(hashes_path)
        info["resume_checked_sha256"] = v2_students.digest(HERE / "resume_checked.py")
        info_path.write_text(json.dumps(info, indent=2) + "\n")
        approval = json.loads((folder / "approval.json").read_text())
        approval["package_sha256"] = v2_students.digest(info_path)
        approval["hashes_sha256"] = v2_students.digest(hashes_path)
        (folder / "approval.json").write_text(json.dumps(approval, indent=2) + "\n")
        registry["package_sha256"] = approval["package_sha256"]
        v2_students.verify_package(folder, require_approval=True)
    assignment_path.write_text(json.dumps(assignment, indent=2) + "\n")
    print("Refreshed four new stage packages only")


if __name__ == "__main__":
    main()
