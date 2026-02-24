from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Dict, List, Tuple

import pandas as pd


@dataclass
class TransformConfig:
    """Configuration knobs for transformation."""
    today: date = date.today()


def _standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Hospital-style: make columns predictable (strip spaces, keep original case)."""
    df = df.copy()
    df.columns = [c.strip() for c in df.columns]
    return df


def _safe_to_datetime(series: pd.Series) -> pd.Series:
    """Convert to datetime; invalid parses become NaT (so validation can catch them)."""
    return pd.to_datetime(series, errors="coerce", utc=False)


def transform_patients(patients: pd.DataFrame, cfg: TransformConfig) -> pd.DataFrame:
    """
    Transform patients:
      - standardize columns
      - normalize gender codes
      - parse dates
      - fill common missing categorical fields
      - derive age (useful for downstream validation/analytics)
    """
    df = _standardize_columns(patients)

    # Synthea uses 'Id' as patient primary key. We'll normalize to patient_id.
    rename_map = {"Id": "patient_id", "BIRTHDATE": "birthdate", "DEATHDATE": "deathdate", "GENDER": "gender"}
    for k, v in rename_map.items():
        if k in df.columns:
            df = df.rename(columns={k: v})

    required_cols = ["patient_id", "birthdate", "gender"]
    for col in required_cols:
        if col not in df.columns:
            # Create missing columns so validation can fail loudly with clear reason
            df[col] = pd.NA

    # Normalize gender: hospital systems commonly standardize to M/F/U (unknown)
    df["gender"] = (
        df["gender"]
        .astype("string")
        .str.strip()
        .str.upper()
        .replace({"MALE": "M", "FEMALE": "F", "UNKNOWN": "U", "": pd.NA})
    )
    df.loc[~df["gender"].isin(["M", "F", "U"]) & df["gender"].notna(), "gender"] = "U"

    # Parse dates
    df["birthdate"] = _safe_to_datetime(df["birthdate"]).dt.date
    if "deathdate" in df.columns:
        df["deathdate"] = _safe_to_datetime(df["deathdate"]).dt.date

    # Fill common categorical fields (helps standardization and reduces null churn)
    for col in ["RACE", "ETHNICITY", "MARITAL", "STATE", "CITY"]:
        if col in df.columns:
            df[col] = df[col].astype("string").str.strip()
            df[col] = df[col].fillna("UNKNOWN").replace({"": "UNKNOWN"})

    # Derive age (common in hospital marts)
    # If birthdate invalid -> age becomes <NA> and validation can catch birthdate issues.
    birth = pd.to_datetime(df["birthdate"], errors="coerce")
    today = pd.Timestamp(cfg.today)
    df["age_years"] = ((today - birth).dt.days / 365.25).astype("Float64")

    # De-duplicate by patient_id (hospital pattern: keep "best" record; here keep first)
    df = df.drop_duplicates(subset=["patient_id"], keep="first")

    return df


def transform_providers(providers: pd.DataFrame) -> pd.DataFrame:
    """
    Transform providers:
      - standardize columns
      - rename keys to provider_id
      - trim strings
      - de-duplicate
    """
    df = _standardize_columns(providers)

    if "Id" in df.columns:
        df = df.rename(columns={"Id": "provider_id"})

    if "provider_id" not in df.columns:
        df["provider_id"] = pd.NA

    # Clean provider name if present
    if "NAME" in df.columns:
        df["NAME"] = df["NAME"].astype("string").str.strip()

    df = df.drop_duplicates(subset=["provider_id"], keep="first")
    return df


def transform_encounters(encounters: pd.DataFrame) -> pd.DataFrame:
    """
    Transform encounters:
      - standardize columns
      - rename encounter keys
      - parse timestamps
      - trim strings
      - de-duplicate
    """
    df = _standardize_columns(encounters)

    rename_map = {"Id": "encounter_id", "START": "start_dt", "STOP": "stop_dt", "PATIENT": "patient_id", "PROVIDER": "provider_id"}
    for k, v in rename_map.items():
        if k in df.columns:
            df = df.rename(columns={k: v})

    # Ensure required columns exist
    for col in ["encounter_id", "patient_id", "start_dt"]:
        if col not in df.columns:
            df[col] = pd.NA

    # Parse timestamps (hospital systems always enforce datetime types for encounter events)
    df["start_dt"] = _safe_to_datetime(df["start_dt"])
    if "stop_dt" in df.columns:
        df["stop_dt"] = _safe_to_datetime(df["stop_dt"])

    # Trim IDs
    for col in ["encounter_id", "patient_id", "provider_id"]:
        if col in df.columns:
            df[col] = df[col].astype("string").str.strip()

    df = df.drop_duplicates(subset=["encounter_id"], keep="first")
    return df


def transform_all(
    patients: pd.DataFrame,
    encounters: pd.DataFrame,
    providers: pd.DataFrame,
    cfg: TransformConfig | None = None,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    cfg = cfg or TransformConfig()
    p = transform_patients(patients, cfg)
    e = transform_encounters(encounters)
    pr = transform_providers(providers)
    return p, e, pr