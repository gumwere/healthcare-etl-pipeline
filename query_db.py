import sqlite3
import pandas as pd

# connect database
conn = sqlite3.connect("healthcare.db")

# SQL query
query = """
SELECT
    provider_id,
    COUNT(*) AS total_visits
FROM encounters
GROUP BY provider_id
ORDER BY total_visits DESC
LIMIT 10;
"""