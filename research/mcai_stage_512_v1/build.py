"""Freeze a new, disjoint Sobol stage using the existing V2 package contract.

No action here starts OpenMC transport. Existing datasets/packages are read-only.
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
import shutil
import sys
import zipfile

import numpy as np
from scipy.stats import qmc

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from reactor_pipeline import v2_students, v2_student_runner  # noqa: E402
from reactor_pipeline.parameter_space import resolve_proposed  # noqa: E402

SOURCE = ROOT / "datasets/v2_512_combined_v1"
SPACE = ROOT / "configs/v2_parameter_space_pilot_scope_v1.json"
PROFILE = ROOT / "configs/v2_calculation_profile_mcai512_80k_48h_research_v1.json"
ASSIGNMENT = HERE / "assignment.json"
CATALOGUE = HERE / "catalogue.json"
PACKAGES = ROOT / "student_packages/mcai_stage_512_v1"
STUDENTS = [f"ogrenci_0{i}" for i in range(1, 5)]
FEATURES = list(v2_students.CONTROLS)
ORDER = ["u235_enrichment_wt_percent", "fuel_temperature_K",
         "moderator_temperature_K", "coolant_pressure_MPa",
         "elemental_boron_ppm", "pin_pitch_cm", "pellet_radius_cm",
         "insertion_percent"]
assert set(ORDER) == set(FEATURES)


def new_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        json.dump(obj, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")


def source_audit():
    manifest = json.loads((SOURCE / "dataset_manifest.json").read_text())
    for name, expected in manifest["output_sha256"].items():
        if v2_students.digest(SOURCE / name) != expected:
            raise ValueError("Old dataset hash changed: " + name)
    with (SOURCE / "scenarios.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    with (SOURCE / "targets_keff.csv").open(newline="") as stream:
        targets = list(csv.DictReader(stream))
    split = json.loads((SOURCE / "splits.json").read_text())
    if len(rows) != 512 or len(targets) != 512:
        raise ValueError("Old row count mismatch")
    ids = [r["scenario_id"] for r in rows]
    if len(set(ids)) != 512 or ids != [r["scenario_id"] for r in targets]:
        raise ValueError("Old scenario/target identity mismatch")
    if [len(split[k]) for k in ("train", "calibration", "test")] != [464, 25, 23]:
        raise ValueError("Old split counts changed")
    if set(split["train"] + split["calibration"] + split["test"]) != set(ids):
        raise ValueError("Old split content mismatch")
    combos = [tuple(r[k] for k in ORDER) for r in rows]
    if len(set(combos)) != 512:
        raise ValueError("Repeated old physical parameter combination")
    attempts = [ROOT / r["source_attempt"] for r in rows]
    statuses = []
    required = ("status.json", "summary.json", "resolved_config.json", "fields.npz")
    for path in attempts:
        if all((path / name).is_file() for name in required):
            statuses.append(json.loads((path / "status.json").read_text()).get("state"))
        else:
            statuses.append("missing_required_source_file")
    counts = {state: statuses.count(state) for state in sorted(set(statuses))}
    if counts != {"completed": 512}:
        raise ValueError(f"Old source attempts not all complete: {counts}")
    report = {
        "dataset_manifest_sha256": v2_students.digest(SOURCE / "dataset_manifest.json"),
        "source_count": 512, "source_attempt_states": counts,
        "unique_scenario_ids": len(set(ids)), "unique_parameter_combinations": len(set(combos)),
        "split_counts": {k: len(split[k]) for k in ("train", "calibration", "test")},
        "split_files": {"identities": str(SOURCE / "scenarios.csv"),
                        "targets": str(SOURCE / "targets_keff.csv"),
                        "membership": str(SOURCE / "splits.json"),
                        "fields": str(SOURCE / "fields.npz")},
        "model_membership": "All 512 target rows exist; frozen combined model used only 464 train rows",
        "physical_acceptance": "PROVISIONAL_EXPLORATORY",
    }
    new_json(HERE / "old_audit.json", report)
    (HERE / "DATA_AUDIT.md").write_text(
        "# Önceki 512 verinin denetimi\n\n"
        f"Manifest SHA-256: `{report['dataset_manifest_sha256']}`. "
        "512/512 benzersiz kimlik ve fiziksel parametre birleşimi; "
        "512/512 kaynak denemede durum `completed` ve dört zorunlu sonuç dosyası mevcut. "
        "Bölmeler 464 eğitim, 25 kalibrasyon, 23 önceden incelenmiş test; "
        "kimlikler çakışmıyor. Birleşik model eğitiminde 464 eğitim kaydı kullanıldı. "
        "Yazılımsal tamamlanma fiziksel kabul değildir; veri statüsü "
        "`PROVISIONAL_EXPLORATORY` olarak kalır.\n\n"
        "Kaynak dosyalar: `datasets/v2_512_combined_v1/scenarios.csv`, "
        "`targets_keff.csv`, `splits.json`, `fields.npz`; ayrıntılı sayım "
        "`old_audit.json` içindedir.\n", encoding="utf-8")
    return rows, report


def make_candidates(old_rows):
    space = v2_students.load_space(SPACE)
    refsha = v2_students.digest(ROOT / space["reference_config"])
    old_ids = {r["scenario_id"] for r in old_rows}
    old_combos = {tuple(float(r[k]) for k in ORDER) for r in old_rows}
    accepted, rejected = [], []
    for segment, seed, need, exponent in (("development", 20261201, 448, 10),
                                          ("final_test", 20261202, 64, 8)):
        sampler = qmc.Sobol(d=8, scramble=True, seed=seed)
        points = sampler.random_base2(exponent)
        count = 0
        for index, point in enumerate(points):
            controls = {key: float(space["ranges"][key]["lower"] +
                                   point[j] * (space["ranges"][key]["upper"] -
                                               space["ranges"][key]["lower"]))
                        for j, key in enumerate(ORDER)}
            try:
                resolve_proposed(controls)
                sid = v2_students.scenario_id(controls, refsha)
                combo = tuple(controls[k] for k in ORDER)
                if sid in old_ids or combo in old_combos:
                    raise ValueError("Duplicate old physical scenario")
            except (ValueError, RuntimeError, UserWarning) as error:
                rejected.append({"segment": segment, "sobol_index": index,
                                 "reason": str(error)})
                continue
            old_ids.add(sid)
            old_combos.add(combo)
            accepted.append({"scenario_id": sid, "controls": controls,
                             "split": segment, "sampling_method": "scrambled_sobol_v1",
                             "sampling_seed": seed, "sobol_index": index})
            count += 1
            if count == need:
                break
        if count != need:
            raise ValueError(f"Only {count}/{need} valid {segment} points")
    if len(accepted) != 512 or len({x["scenario_id"] for x in accepted}) != 512:
        raise ValueError("New candidate count/identity error")
    with (HERE / "candidate_512.csv").open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["scenario_id", "split", "sampling_method",
                                                    "sampling_seed", "sobol_index", *ORDER])
        writer.writeheader()
        writer.writerows([{k: r[k] if k not in ORDER else r["controls"][k]
                           for k in writer.fieldnames} for r in accepted])
    return accepted, rejected, space, refsha


def main():
    if CATALOGUE.exists() or PACKAGES.exists() or PROFILE.exists():
        raise FileExistsError("Stage 512 already exists; refusing to overwrite")
    old_rows, audit = source_audit()
    selected, rejected, space, refsha = make_candidates(old_rows)
    old_profile = v2_students.load_profile(ROOT / "configs/v2_calculation_profile_halton128_80k_24h_research_v1.json")
    if old_profile["calculation"] != {"particles_per_generation": 80000, "batches": 600,
                                      "inactive": 300, "generations_per_batch": 1, "threads": 6}:
        raise ValueError("Old transport budget changed")
    profile = {"schema_version": 1, "profile_id": "mcai_stage_512_80k_48h_research_v1",
               "status": "approved", "purpose": "New 512 stage; four sequential 128-case student groups",
               "calculation": old_profile["calculation"], "seed_base": 200001,
               "group_runtime_budget_seconds": 172800,
               "production_approval": "technical_research_transport_only",
               "decision_source": "User stage-512 package request, 2026-12-01"}
    new_json(PROFILE, profile)
    new_json(Path(str(PROFILE) + ".approval.json"),
             {"status": "approved", "document_sha256": v2_students.digest(PROFILE),
              "reviewer": "danisman: user stage-512 package request 2026-12-01",
              "physical_acceptance": "not_assessed", "training_acceptance": "not_granted"})
    catalogue = {"schema": "beavrs_v2_scenario_list_v1", "state": "production_ready",
                 "model": space["model"], "space_id": space["space_id"],
                 "space_sha256": v2_students.digest(SPACE), "profile_id": profile["profile_id"],
                 "profile_sha256": v2_students.digest(PROFILE),
                 "reference_config_sha256": refsha, "sampling_seed": 20261201,
                 "sampling_method": "two_scrambled_sobol_streams_v1",
                 "requested_count": 512, "scenario_count": 512,
                 "generation_status": "complete", "scenarios": selected,
                 "rejected": rejected, "calculation_profile_separate": True,
                 "final_test_policy": "64 frozen before transport; excluded from model development"}
    new_json(CATALOGUE, catalogue)
    v2_students.allocate(CATALOGUE, STUDENTS, PACKAGES, space_path=SPACE, profile_path=PROFILE)
    assignment = {"schema": "v2_student_assignment_v1", "status": "new_stage_512_technical_research",
                  "source_catalogues": {"512": str(CATALOGUE.relative_to(ROOT))},
                  "packages": {}, "scenarios": {}}
    for student in STUDENTS:
        package_id = f"v2_{student}_{space['space_id']}"
        package = PACKAGES / package_id
        manifest = json.loads((package / "manifest.json").read_text())
        if len(manifest["experiments"]) != 128:
            raise ValueError("Student case count differs")
        with (package / "README.md").open("a") as stream:
            stream.write("\nBu paket yeni MCAI stage_512 araştırma grubudur; "
                         "128 koşu, 48 saatlik grup tavanı. `completed` fiziksel kabul değildir.\n"
                         "Proje kökünde `openmc-proje` WSL Conda ortamında:\n\n"
                         f"- Ön kontrol: `python scripts/v2_student_production.py preflight student_packages/mcai_stage_512_v1/{package_id}`\n"
                         f"- Başlat: `python scripts/v2_student_production.py launch student_packages/mcai_stage_512_v1/{package_id}`\n"
                         f"- Durum: `python scripts/v2_student_production.py status student_packages/mcai_stage_512_v1/{package_id}`\n"
                         f"- Durdur: `python scripts/v2_student_production.py stop student_packages/mcai_stage_512_v1/{package_id}`\n"
                         f"- Kesintiden sonra doğrulanmış açık devam: `python research/mcai_stage_512_v1/resume_checked.py student_packages/mcai_stage_512_v1/{package_id}`\n"
                         f"- Teslim: `python scripts/v2_transfer.py export student_packages/mcai_stage_512_v1/{package_id} deliveries/{package_id}.zip`\n"
                         "Nükleer veri yolu `OPENMC_CROSS_SECTIONS` ile ayarlanır. "
                         "İlk çalıştırmadan önce OpenMC 0.16.0, ENDF/B-VIII.0 ve boş disk alanını kontrol edin. "
                         "Başlat komutu başarısız/durmuş grubu otomatik sürdürmez. "
                         "`budget_exhausted` mevcut runner ile sürdürülemez; danışmana bildirin.\n")
        hashes_path = package / "SHA256SUMS.json"
        hashes = json.loads(hashes_path.read_text())
        hashes["README.md"] = v2_students.digest(package / "README.md")
        hashes_path.write_text(json.dumps(hashes, indent=2) + "\n")
        info_path = package / "package.json"
        info = json.loads(info_path.read_text())
        info["hashes_sha256"] = v2_students.digest(hashes_path)
        info["resume_checked_sha256"] = v2_students.digest(HERE / "resume_checked.py")
        info_path.write_text(json.dumps(info, indent=2) + "\n")
        new_json(package / "approval.json", {"status": "approved",
                 "authorization": "user stage-512 technical package request 2026-12-01",
                 "meaning": "Transport preparation only; no physical or ML acceptance",
                 "package_sha256": v2_students.digest(info_path),
                 "hashes_sha256": v2_students.digest(hashes_path)})
        v2_students.verify_package(package, require_approval=True)
        assignment["packages"][package_id] = {"owner": student, "stage": "stage_512",
            "package_sha256": v2_students.digest(info_path),
            "manifest_sha256": v2_students.digest(package / "manifest.json"),
            "scenario_ids": [x["scenario_id"] for x in manifest["experiments"]]}
        for case in manifest["experiments"]:
            assignment["scenarios"][case["scenario_id"]] = {"owner": student,
                "stage": "stage_512", "split": next(x["split"] for x in selected
                                                          if x["scenario_id"] == case["scenario_id"])}
    new_json(ASSIGNMENT, assignment)
    new_json(HERE / "generation_report.json", {"old_audit": audit,
             "new_count": 512, "development": 448, "final_test": 64,
             "per_student": 128, "rejected_count": len(rejected),
             "catalogue_sha256": v2_students.digest(CATALOGUE),
             "profile_sha256": v2_students.digest(PROFILE)})
    print(json.dumps({"new": 512, "packages": 4, "rejected": len(rejected)}, indent=2))


if __name__ == "__main__":
    main()
