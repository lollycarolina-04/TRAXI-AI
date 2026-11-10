import pandas as pd
from sqlalchemy import create_engine, text

# Koneksi PostgreSQL TRAXI
DATABASE_URL = "postgresql://traxi_user:traxi_dev_2026@localhost:5432/traxi_db"

engine = create_engine(DATABASE_URL)

query = """
WITH matched AS (
    SELECT
        s.id AS source_id,
        f.id AS target_id,
        s.timestamp AS prediction_timestamp,
        s.location,
        s.current_speed,
        s.free_flow_speed,
        s.current_travel_time,
        s.confidence,
        s.road_closure,
        f.current_speed AS target_speed,
        f.free_flow_speed AS target_free_flow
    FROM traffic_observations s
    JOIN LATERAL (
        SELECT *
        FROM traffic_observations f
        WHERE f.latitude = s.latitude
          AND f.longitude = s.longitude
          AND f.timestamp BETWEEN
              s.timestamp + INTERVAL '2 hours 45 minutes'
              AND s.timestamp + INTERVAL '3 hours 15 minutes'
        ORDER BY ABS(EXTRACT(EPOCH FROM (
            f.timestamp - (s.timestamp + INTERVAL '3 hours')
        )))
        LIMIT 1
    ) f ON TRUE
    WHERE s.current_speed IS NOT NULL
      AND s.free_flow_speed IS NOT NULL
      AND s.free_flow_speed <> 0
      AND s.current_travel_time IS NOT NULL
      AND f.current_speed IS NOT NULL
      AND f.free_flow_speed IS NOT NULL
      AND f.free_flow_speed <> 0
),
dataset AS (
    SELECT
        source_id,
        target_id,
        CASE
            WHEN location = 'Pintu 1Batamindo'
                THEN 'Pintu 1 Batamindo'
            ELSE location
        END AS location,
        prediction_timestamp,
        EXTRACT(HOUR FROM prediction_timestamp)::INTEGER AS hour,
        EXTRACT(DOW FROM prediction_timestamp)::INTEGER AS day_of_week,
        current_speed,
        free_flow_speed,
        current_speed / free_flow_speed AS speed_ratio,
        current_travel_time,
        confidence,
        road_closure,
        target_speed / target_free_flow AS target_speed_ratio
    FROM matched
)
SELECT *
FROM dataset
ORDER BY prediction_timestamp;
"""

df = pd.read_sql_query(text(query), engine)

df.to_csv("traffic_training_dataset.csv", index=False)

print(f"Dataset berhasil dibuat: {len(df)} baris")
print("Kolom dataset:")
print(df.columns.tolist())
