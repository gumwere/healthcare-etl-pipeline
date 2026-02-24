import pandas as pd
import os

RAW = "data/raw"
SCALE = 20   # adjust size here


def scale_table(file):

    path = f"{RAW}/{file}"

    df = pd.read_csv(path)

    scaled = pd.concat([df]*SCALE, ignore_index=True)

    # create new unique IDs if needed
    if "Id" in scaled.columns:
        scaled["Id"] = scaled.index.astype(str)

    scaled.to_csv(
        f"{RAW}/scaled_{file}",
        index=False
    )

    print(f"Scaled {file} → {len(scaled)} rows")


tables = [
    "patients.csv",
    "encounters.csv",
    "providers.csv"
]

for t in tables:
    scale_table(t)