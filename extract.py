import pandas as pd

def extract():

    patients = pd.read_csv("data/raw/patients.csv")
    encounters = pd.read_csv("data/raw/encounters.csv")
    providers = pd.read_csv("data/raw/providers.csv")

    return patients, encounters, providers

import pandas as pd

patients = pd.read_csv("data/raw/patients.csv")

large = pd.concat([patients]*20)

large.reset_index(drop=True, inplace=True)

large.to_csv(
"data/raw/patients_large.csv",
index=False
)