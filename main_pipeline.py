import time

from quality import calculate_quality_score
from logger import log_run

from pathlib import Path
import pandas as pd

from transform import transform_all
from validate import run_all_validations, print_report

BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = BASE_DIR / "data" / "raw"

start = time.time()

# 1) EXTRACT
patients = pd.read_csv(RAW_DIR / "scaled_patients.csv")
encounters = pd.read_csv(RAW_DIR / "scaled_encounters.csv")
providers = pd.read_csv(RAW_DIR / "scaled_providers.csv")

print(f"Loaded rows -> patients: {len(patients):,} | encounters: {len(encounters):,} | providers: {len(providers):,}")

# 2) TRANSFORM
patients_t, encounters_t, providers_t = transform_all(patients, encounters, providers)
patients_t, encounters_t, providers_t = transform_all(patients, encounters, providers)

# -------- FIX REFERENTIAL INTEGRITY --------

valid_patients = set(patients_t["patient_id"].astype(str))
valid_providers = set(providers_t["provider_id"].astype(str))

before = len(encounters_t)

# -------- QUARANTINE BAD RECORDS --------
import os
os.makedirs("data/quarantine", exist_ok=True)

orphan_patients = ~encounters_t["patient_id"].astype(str).isin(valid_patients)

orphan_providers = (
    encounters_t["provider_id"].notna()
    & ~encounters_t["provider_id"].astype(str).isin(valid_providers)
)

encounters_t[orphan_patients].to_csv(
    "data/quarantine/orphan_patient_encounters.csv",
    index=False
)

encounters_t[orphan_providers].to_csv(
    "data/quarantine/orphan_provider_encounters.csv",
    index=False
)

# -------- REMOVE ORPHANS FROM LOAD --------
encounters_t = encounters_t[
    encounters_t["patient_id"].astype(str).isin(valid_patients)
]

encounters_t = encounters_t[
    encounters_t["provider_id"].isna()
    | encounters_t["provider_id"].astype(str).isin(valid_providers)
]

after = len(encounters_t)

print(
    f"Referential integrity fix -> quarantined {before-after:,} orphan encounters"
)

# 3) VALIDATE
vr_p, vr_e, vr_pr, vr_ri = run_all_validations(patients_t, encounters_t, providers_t)
print("PATIENTS"); print_report(vr_p)
print("ENCOUNTERS"); print_report(vr_e)
print("PROVIDERS"); print_report(vr_pr)
print("REFERENTIAL INTEGRITY"); print_report(vr_ri)

reports = [vr_p, vr_e, vr_pr, vr_ri]

score = calculate_quality_score(reports)

print(f"\n⭐ Data Quality Score: {score}%")

log_run(f"Pipeline completed with quality score {score}%")

# If anything fails, stop the pipeline (hospital pattern: fail-fast)
all_passed = vr_p.passed and vr_e.passed and vr_pr.passed and vr_ri.passed
if not all_passed:
    raise SystemExit("Validation failed. Fix data before loading.")

print("✅ Transform + Validation complete. Ready to load into database.")

from load import load_sqlite

# Load into SQLite after validation passes
load_sqlite(patients_t, encounters_t, providers_t, db_path="healthcare.db")

print(f"Pipeline runtime: {time.time() - start:.2f} seconds")