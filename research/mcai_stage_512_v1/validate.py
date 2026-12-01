"""Read-only stage-512 integrity and preflight; never launches transport."""
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from reactor_pipeline import v2_students, v2_student_runner  # noqa: E402
from reactor_pipeline.parameter_space import resolve_proposed  # noqa: E402


def main():
    catalogue = json.loads((HERE / "catalogue.json").read_text())
    assignment = json.loads((HERE / "assignment.json").read_text())
    old = list(csv.DictReader((ROOT / "datasets/v2_512_combined_v1/scenarios.csv").open()))
    new = list(csv.DictReader((HERE / "candidate_512.csv").open()))
    if len(new) != 512 or len({r["scenario_id"] for r in new}) != 512:
        raise ValueError("Candidate count/identity")
    if len({r["scenario_id"] for r in new} & {r["scenario_id"] for r in old}):
        raise ValueError("Old/new identity overlap")
    keys = ["u235_enrichment_wt_percent", "fuel_temperature_K", "moderator_temperature_K",
            "coolant_pressure_MPa", "elemental_boron_ppm", "pin_pitch_cm",
            "pellet_radius_cm", "insertion_percent"]
    if {tuple(float(r[k]) for k in keys) for r in new} & \
       {tuple(float(r[k]) for k in keys) for r in old}:
        raise ValueError("Old/new physical combination overlap")
    if sum(r["split"] == "development" for r in new) != 448 or \
       sum(r["split"] == "final_test" for r in new) != 64:
        raise ValueError("New split count")
    if catalogue["scenario_count"] != 512 or len(assignment["packages"]) != 4:
        raise ValueError("Catalogue or assignment count")
    packages = []
    for package_id, pin in assignment["packages"].items():
        package = ROOT / "student_packages/mcai_stage_512_v1" / package_id
        v2_students.verify_package(package, require_approval=True)
        manifest = json.loads((package / "manifest.json").read_text())
        if len(manifest["experiments"]) != 128 or len(pin["scenario_ids"]) != 128:
            raise ValueError("Package count")
        if {x["scenario_id"] for x in manifest["experiments"]} != set(pin["scenario_ids"]):
            raise ValueError("Assignment mismatch")
        if v2_student_runner.status(package)["state"] != "not_started":
            raise ValueError("Unexpected existing group")
        check = v2_student_runner.preflight(package)
        if len(check["cases"]) != 128 or check["transport_started"] is not False:
            raise ValueError("Preflight failure")
        packages.append({"package": package_id, "cases": 128,
                         "preflight": "passed", "status": "not_started",
                         "development": sum(assignment["scenarios"][x]["split"] == "development"
                                            for x in pin["scenario_ids"]),
                         "final_test": sum(assignment["scenarios"][x]["split"] == "final_test"
                                           for x in pin["scenario_ids"])})
    if {x["development"] for x in packages} != {112} or \
       {x["final_test"] for x in packages} != {16}:
        raise ValueError("Per-student split distribution")
    result = {"new_scenarios": 512, "old_new_overlap": 0, "packages": packages,
              "openmc_transport_started": False}
    (HERE / "TECHNICAL_TEST_REPORT.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
