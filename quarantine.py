import os

def quarantine_data(df, condition, filename):

    bad_records = df[condition]

    if len(bad_records) > 0:

        os.makedirs("data/quarantine", exist_ok=True)

        bad_records.to_csv(
            f"data/quarantine/{filename}",
            index=False
        )

        print(f"⚠ Quarantined {len(bad_records)} records")