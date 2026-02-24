from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

import pandas as pd


@dataclass
class ValidationReport:
    """Structured validation output you can print or save for governance/audit."""
    passed: bool
    checks: List[Dict]


def _add_check(checks: List[Dict], name: str, passed: bool, details: Dict) -> None:
    checks.append({"check": name, "passed": bool(passed), **details})


def validate_patients(patients: pd.DataFrame) -> ValidationReport:
    checks: List[Dict] = []

    # 1) Required fields
    missing_id = patients["patient_id"].isna().sum()
    _add_check(
        checks,
        "patients.required.patient_id",
        passed=(missing_id == 0),
        details={"missing_count": int(missing_id)},
    )

    missing_birth = patients["birthdate"].isna().sum()
    _add_check(
        checks,
        "patients.required.birthdate",
        passed=(missing_birth == 0),
        details={"missing_count": int(missing_birth)},
    )

    missing_gender = patients["gender"].isna().sum()
    _add_check(
        checks,
        "patients.required.gender",
        passed=(missing_gender == 0),
        details={"missing_count": int(missing_gender)},
    )

    # 2) Uniqueness
    dup_ids = patients["patient_id"].duplicated().sum()
    _add_check(
        checks,
        "patients.unique.patient_id",
        passed=(dup_ids == 0),
        details={"duplicate_count": int(dup_ids)},
    )

    # 3) Domain / range checks (typical hospital checks)
    # Age must be plausible: 0..120
    if "age_years" in patients.columns:
        invalid_age = patients["age_years"].notna() & ((patients["age_years"] < 0) | (patients["age_years"] > 120))
        _add_check(
            checks,
            "patients.range.age_years_0_120",
            passed=(invalid_age.sum() == 0),
            details={"invalid_count": int(invalid_age.sum())},
        )

    # Gender codes limited to M/F/U
    invalid_gender = patients["gender"].notna() & (~patients["gender"].isin(["M", "F", "U"]))
    _add_check(
        checks,
        "patients.domain.gender_MFU",
        passed=(invalid_gender.sum() == 0),
        details={"invalid_count": int(invalid_gender.sum())},
    )

    passed = all(c["passed"] for c in checks)
    return ValidationReport(passed=passed, checks=checks)


def validate_providers(providers: pd.DataFrame) -> ValidationReport:
    checks: List[Dict] = []

    missing_id = providers["provider_id"].isna().sum()
    _add_check(
        checks,
        "providers.required.provider_id",
        passed=(missing_id == 0),
        details={"missing_count": int(missing_id)},
    )

    dup_ids = providers["provider_id"].duplicated().sum()
    _add_check(
        checks,
        "providers.unique.provider_id",
        passed=(dup_ids == 0),
        details={"duplicate_count": int(dup_ids)},
    )

    passed = all(c["passed"] for c in checks)
    return ValidationReport(passed=passed, checks=checks)


def validate_encounters(encounters: pd.DataFrame) -> ValidationReport:
    checks: List[Dict] = []

    missing_id = encounters["encounter_id"].isna().sum()
    _add_check(
        checks,
        "encounters.required.encounter_id",
        passed=(missing_id == 0),
        details={"missing_count": int(missing_id)},
    )

    missing_patient = encounters["patient_id"].isna().sum()
    _add_check(
        checks,
        "encounters.required.patient_id",
        passed=(missing_patient == 0),
        details={"missing_count": int(missing_patient)},
    )

    missing_start = encounters["start_dt"].isna().sum()
    _add_check(
        checks,
        "encounters.required.start_dt",
        passed=(missing_start == 0),
        details={"missing_count": int(missing_start)},
    )

    dup_ids = encounters["encounter_id"].duplicated().sum()
    _add_check(
        checks,
        "encounters.unique.encounter_id",
        passed=(dup_ids == 0),
        details={"duplicate_count": int(dup_ids)},
    )

    # Encounter stop should be >= start when stop exists
    if "stop_dt" in encounters.columns:
        has_stop = encounters["stop_dt"].notna() & encounters["start_dt"].notna()
        invalid_window = has_stop & (encounters["stop_dt"] < encounters["start_dt"])
        _add_check(
            checks,
            "encounters.logic.stop_after_start",
            passed=(invalid_window.sum() == 0),
            details={"invalid_count": int(invalid_window.sum())},
        )

    passed = all(c["passed"] for c in checks)
    return ValidationReport(passed=passed, checks=checks)


def validate_referential_integrity(
    patients: pd.DataFrame,
    encounters: pd.DataFrame,
    providers: pd.DataFrame,
) -> ValidationReport:
    checks: List[Dict] = []

    # encounters.patient_id must exist in patients.patient_id
    missing_patients = ~encounters["patient_id"].isin(patients["patient_id"])
    _add_check(
        checks,
        "ri.encounters_patient_exists",
        passed=(missing_patients.sum() == 0),
        details={"orphan_encounters": int(missing_patients.sum())},
    )

    # encounters.provider_id should exist in providers.provider_id when provider_id present
    if "provider_id" in encounters.columns and "provider_id" in providers.columns:
        non_null = encounters["provider_id"].notna()
        missing_providers = non_null & (~encounters["provider_id"].isin(providers["provider_id"]))
        _add_check(
            checks,
            "ri.encounters_provider_exists",
            passed=(missing_providers.sum() == 0),
            details={"orphan_encounters": int(missing_providers.sum())},
        )

    passed = all(c["passed"] for c in checks)
    return ValidationReport(passed=passed, checks=checks)


def run_all_validations(
    patients: pd.DataFrame,
    encounters: pd.DataFrame,
    providers: pd.DataFrame,
) -> Tuple[ValidationReport, ValidationReport, ValidationReport, ValidationReport]:
    vr_p = validate_patients(patients)
    vr_e = validate_encounters(encounters)
    vr_pr = validate_providers(providers)
    vr_ri = validate_referential_integrity(patients, encounters, providers)
    return vr_p, vr_e, vr_pr, vr_ri


def print_report(report: ValidationReport) -> None:
    status = "✅ PASS" if report.passed else "❌ FAIL"
    print(status)
    for c in report.checks:
        icon = "✅" if c["passed"] else "❌"
        details = {k: v for k, v in c.items() if k not in ["check", "passed"]}
        print(f"  {icon} {c['check']}  {details}")