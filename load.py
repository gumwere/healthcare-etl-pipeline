import sqlite3
import pandas as pd

def load_sqlite(patients: pd.DataFrame, encounters: pd.DataFrame, providers: pd.DataFrame, db_path: str = "healthcare.db"):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # --- Hospital-style: define a simple normalized schema ---
    cur.executescript("""
    PRAGMA foreign_keys = ON;

    DROP TABLE IF EXISTS encounters;
    DROP TABLE IF EXISTS providers;
    DROP TABLE IF EXISTS patients;

    CREATE TABLE patients (
        patient_id TEXT PRIMARY KEY,
        birthdate  TEXT,
        deathdate  TEXT,
        gender     TEXT,
        age_years  REAL
    );

    CREATE TABLE providers (
        provider_id TEXT PRIMARY KEY,
        name        TEXT
    );

    CREATE TABLE encounters (
        encounter_id TEXT PRIMARY KEY,
        patient_id   TEXT NOT NULL,
        provider_id  TEXT,
        start_dt     TEXT NOT NULL,
        stop_dt      TEXT,
        FOREIGN KEY(patient_id) REFERENCES patients(patient_id),
        FOREIGN KEY(provider_id) REFERENCES providers(provider_id)
    );

    CREATE INDEX idx_enc_patient ON encounters(patient_id);
    CREATE INDEX idx_enc_provider ON encounters(provider_id);
    """)

    # --- Load (only columns that exist) ---
    # Patients
    p_cols = [c for c in ["patient_id", "birthdate", "deathdate", "gender", "age_years"] if c in patients.columns]
    patients[p_cols].to_sql("patients", conn, if_exists="append", index=False)

    # Providers
    pr = providers.copy()
    if "NAME" in pr.columns and "name" not in pr.columns:
        pr["name"] = pr["NAME"]
    pr_cols = [c for c in ["provider_id", "name"] if c in pr.columns]
    pr[pr_cols].to_sql("providers", conn, if_exists="append", index=False)

    # Encounters
    e_cols = [c for c in ["encounter_id", "patient_id", "provider_id", "start_dt", "stop_dt"] if c in encounters.columns]
    encounters[e_cols].to_sql("encounters", conn, if_exists="append", index=False)

    conn.commit()
    conn.close()
    print(f"✅ Loaded SQLite DB: {db_path}")