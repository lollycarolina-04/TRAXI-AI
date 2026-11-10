
import os
import time
import logging
from datetime import datetime
from zoneinfo import ZoneInfo

import requests
import psycopg2
from dotenv import load_dotenv

load_dotenv()

# ==============================
# CONFIGURATION
# ==============================

TOMTOM_API_KEY = os.getenv("TOMTOM_API_KEY")

DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "port": os.getenv("DB_PORT"),
    "dbname": os.getenv("DB_NAME"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
}

TOMTOM_URL = (
    "https://api.tomtom.com/traffic/services/"
    "4/flowSegmentData/absolute/10/json"
)

INTERVAL = 900  # 15 minutes
TIMEZONE = ZoneInfo("Asia/Jakarta")

LOCATIONS = [
    {
        "name": "Batam Centre",
        "latitude": 1.1019397397273298,
        "longitude": 104.03852537287854,
    },
    {
        "name": "Batamindo",
        "latitude": 1.0681798721393116,
        "longitude": 104.02307316689026,
    },
    {
        "name": "Pintu 1 Batamindo",
        "latitude": 1.0676101202959312,
        "longitude": 104.02272524396386,
    },
    {
        "name": "Bundaran Barelang",
        "latitude": 1.0380063535293802,
        "longitude": 103.99739200700849,
    },
    {
        "name": "Bukit Daeng",
        "latitude": 1.0534946133067,
        "longitude": 104.00973722381086,
    },
    {
        "name": "Jembatan Sei Ladi",
        "latitude": 1.1113056409390076,
        "longitude": 104.01090933935437,
    },
]

# ==============================
# LOGGING
# ==============================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)


# ==============================
# FETCH TOMTOM DATA
# ==============================

def fetch_traffic(session, location):

    params = {
        "key": TOMTOM_API_KEY,
        "point": (
            f"{location['latitude']},"
            f"{location['longitude']}"
        ),
    }

    response = session.get(
        TOMTOM_URL,
        params=params,
        timeout=20,
    )

    response.raise_for_status()

    data = response.json().get("flowSegmentData")

    if not isinstance(data, dict):
        raise ValueError("flowSegmentData tidak ditemukan")

    required_fields = [
        "currentSpeed",
        "freeFlowSpeed",
        "currentTravelTime",
        "freeFlowTravelTime",
        "confidence",
        "roadClosure",
    ]

    missing = [
        field for field in required_fields
        if field not in data or data[field] is None
    ]

    if missing:
        raise ValueError(
            f"Data tidak lengkap: {missing}"
        )

    if data["freeFlowSpeed"] <= 0:
        raise ValueError("freeFlowSpeed tidak valid")

    return data


# ==============================
# SAVE TO POSTGRESQL
# ==============================

def save_traffic(cursor, location, data, timestamp):

    cursor.execute(
        """
        INSERT INTO traffic_observations (
            timestamp,
            location,
            latitude,
            longitude,
            current_speed,
            free_flow_speed,
            current_travel_time,
            free_flow_travel_time,
            confidence,
            road_closure
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            timestamp,
            location["name"],
            location["latitude"],
            location["longitude"],
            data["currentSpeed"],
            data["freeFlowSpeed"],
            data["currentTravelTime"],
            data["freeFlowTravelTime"],
            data["confidence"],
            data["roadClosure"],
        ),
    )


# ==============================
# COLLECT TRAFFIC
# ==============================

def collect_traffic():

    if not TOMTOM_API_KEY:
        logging.error("TOMTOM_API_KEY tidak ditemukan")
        return

    collected = 0
    failed = 0

    timestamp = datetime.now(TIMEZONE).replace(
        tzinfo=None
    )

    try:
        with psycopg2.connect(**DB_CONFIG) as conn:

            with conn.cursor() as cursor:

                with requests.Session() as session:

                    for location in LOCATIONS:

                        name = location["name"]

                        try:
                            logging.info(
                                f"Mengambil data: {name}"
                            )

                            data = fetch_traffic(
                                session,
                                location
                            )

                            save_traffic(
                                cursor,
                                location,
                                data,
                                timestamp
                            )

                            collected += 1

                            logging.info(
                                f"Berhasil: {name} | "
                                f"Speed: {data['currentSpeed']} km/h | "
                                f"Free flow: {data['freeFlowSpeed']} km/h"
                            )

                        except requests.RequestException as error:
                            failed += 1
                            logging.error(
                                f"API gagal ({name}): {error}"
                            )

                        except (ValueError, KeyError) as error:
                            failed += 1
                            logging.error(
                                f"Data tidak valid ({name}): {error}"
                            )

        logging.info(
            f"Siklus selesai | Berhasil: {collected} | "
            f"Gagal: {failed}"
        )

    except psycopg2.Error as error:
        logging.exception(
            f"Database error: {error}"
        )


# ==============================
# MAIN LOOP
# ==============================

if __name__ == "__main__":

    logging.info("TRAXI Traffic Collector started")
    logging.info("Collection interval: 15 minutes")

    while True:

        cycle_start = time.monotonic()

        collect_traffic()

        elapsed = time.monotonic() - cycle_start

        sleep_time = max(0, INTERVAL - elapsed)

        logging.info(
            f"Menunggu {sleep_time:.0f} detik "
            "untuk siklus berikutnya"
        )

        time.sleep(sleep_time)
