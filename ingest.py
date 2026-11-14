"""
Football Analytics Data Platform - High-Throughput Ingestion Engine (Bronze Layer)
Extracts and loads all 380 Premier League 2015/16 matches (~1,000,000+ events)
into PostgreSQL with batch chunking, network retries, and resume capability.
"""

import os
import time
import json
import requests
import psycopg2
from psycopg2.extras import execute_values

DB_PARAMS = {
    "dbname": "football_db",
    "user": "postgres",
    "password": "postgres",
    "host": "localhost",
    "port": "5432"
}

COMPETITION_ID = 2   # Premier League
SEASON_ID = 27       # 2015/2016 Season

MATCHES_URL = f"https://raw.githubusercontent.com/statsbomb/open-data/master/data/matches/{COMPETITION_ID}/{SEASON_ID}.json"
EVENTS_URL_TEMPLATE = "https://raw.githubusercontent.com/statsbomb/open-data/master/data/events/{match_id}.json"

RAW_DIR = os.path.join("data", "raw")
RAW_EVENTS_DIR = os.path.join(RAW_DIR, "events")

CHUNK_SIZE = 5000


def get_db_connection():
    """Establishes and returns a connection to the PostgreSQL database."""
    return psycopg2.connect(**DB_PARAMS)


def init_schema(conn):
    """Initializes tables and indexes from schema.sql if they do not exist."""
    schema_path = "schema.sql"
    if os.path.exists(schema_path):
        with open(schema_path, "r", encoding="utf-8") as f:
            schema_sql = f.read()
        with conn.cursor() as cur:
            cur.execute(schema_sql)
        conn.commit()
        print("Schema verified / initialized successfully.")
    else:
        print(f"Warning: {schema_path} not found. Skipping schema initialization.")


def ensure_raw_directories():
    """Ensures local raw audit storage directories exist per [DEC-101]."""
    os.makedirs(RAW_EVENTS_DIR, exist_ok=True)


def fetch_with_retry(url, retries=3, backoff=2, timeout=15):
    """
    Fetches JSON from URL with exponential backoff retry logic.
    Guarantees network resilience during long-running batch ingestion.
    """
    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(url, timeout=timeout)
            resp.raise_for_status()
            return resp.json()
        except (requests.RequestException, ValueError) as e:
            if attempt < retries:
                sleep_time = backoff ** attempt
                print(f"  [Network Retry {attempt}/{retries}] Failed fetching {url}: {e}. Retrying in {sleep_time}s...")
                time.sleep(sleep_time)
            else:
                raise RuntimeError(f"Exhausted {retries} retries fetching {url}: {e}")


def ingest_all_matches(conn):
    """
    Fetches all 380 match records for Premier League 2015/16 and upserts
    them into the matches table. Returns the list of match objects.
    """
    print(f"\n--- Step 1.1: Fetching Match Catalog ({MATCHES_URL}) ---")
    matches_file = os.path.join(RAW_DIR, "matches.json")

    # Check local disk cache first (offline replay support per DEC-101)
    if os.path.exists(matches_file):
        print(f"Loading match catalog from local cache: {matches_file}")
        with open(matches_file, "r", encoding="utf-8") as f:
            matches_data = json.load(f)
    else:
        matches_data = fetch_with_retry(MATCHES_URL)
        with open(matches_file, "w", encoding="utf-8") as f:
            json.dump(matches_data, f, indent=2)
        print(f"Saved match catalog to local cache: {matches_file}")

    print(f"Extracted {len(matches_data)} matches from season catalog.")

    # Prepare match records for batch upsert
    match_records = []
    for m in matches_data:
        record = (
            m["match_id"],
            m.get("match_date"),
            m.get("home_team", {}).get("home_team_name"),
            m.get("away_team", {}).get("away_team_name"),
            m.get("home_score"),
            m.get("away_score")
        )
        match_records.append(record)

    upsert_query = """
        INSERT INTO matches (match_id, match_date, home_team, away_team, home_score, away_score)
        VALUES %s
        ON CONFLICT (match_id) DO UPDATE SET
            match_date = EXCLUDED.match_date,
            home_team = EXCLUDED.home_team,
            away_team = EXCLUDED.away_team,
            home_score = EXCLUDED.home_score,
            away_score = EXCLUDED.away_score;
    """

    with conn.cursor() as cur:
        execute_values(cur, upsert_query, match_records)
    conn.commit()
    print(f"Successfully upserted {len(match_records)} matches into 'matches' table.\n")

    return matches_data


def get_already_ingested_match_ids(conn):
    """
    Returns a set of match_ids that already have events recorded in PostgreSQL.
    Enables instant pipeline resumption if the ingestion was previously stopped.
    """
    query = """
        SELECT match_id
        FROM events
        GROUP BY match_id
        HAVING COUNT(*) > 500;
    """
    with conn.cursor() as cur:
        cur.execute(query)
        completed = {row[0] for row in cur.fetchall()}
    return completed


def determine_outcome(event):
    """
    Implements [DEC-110]: Explicit Normalization of Implicit Outcome Signals.
    Returns True/False for events with outcome concepts, or None if inapplicable.
    """
    type_obj = event.get("type")
    if not type_obj:
        return None
    type_name = type_obj.get("name", "")
    type_key = type_name.lower().replace(" ", "_")

    action_dict = event.get(type_key)
    if not action_dict and type_name in event:
        action_dict = event[type_name]

    if action_dict and isinstance(action_dict, dict):
        if "outcome" not in action_dict:
            # StatsBomb implicit success rule: absence of outcome key implies SUCCESS
            return True
        else:
            outcome_obj = action_dict.get("outcome")
            if isinstance(outcome_obj, dict):
                outcome_name = outcome_obj.get("name", "")
                return outcome_name in ["Complete", "Won", "Goal", "Success", "Scored"]

    return None


def ingest_match_events(conn, match_id, match_label):
    """
    Fetches raw event JSON for a single match, parses records, and batch-inserts
    them into PostgreSQL using execute_values with ON CONFLICT (id) DO NOTHING.
    """
    raw_event_file = os.path.join(RAW_EVENTS_DIR, f"{match_id}.json")

    # Read from local cache or fetch over network
    if os.path.exists(raw_event_file):
        with open(raw_event_file, "r", encoding="utf-8") as f:
            events_data = json.load(f)
    else:
        url = EVENTS_URL_TEMPLATE.format(match_id=match_id)
        events_data = fetch_with_retry(url)
        with open(raw_event_file, "w", encoding="utf-8") as f:
            json.dump(events_data, f)

    event_records = []
    for event in events_data:
        location = event.get("location")
        loc_x = location[0] if location and len(location) >= 2 else None
        loc_y = location[1] if location and len(location) >= 2 else None

        record = (
            event["id"],
            match_id,
            event.get("index"),
            event.get("period"),
            event.get("timestamp"),
            event.get("minute"),
            event.get("second"),
            event.get("type", {}).get("name"),
            event.get("possession_team", {}).get("name"),
            event.get("play_pattern", {}).get("name"),
            event.get("team", {}).get("name"),
            event.get("player", {}).get("name"),
            event.get("position", {}).get("name"),
            loc_x,
            loc_y,
            determine_outcome(event),
            json.dumps(event)  # Hybrid storage: full raw JSON in JSONB
        )
        event_records.append(record)

    insert_query = """
        INSERT INTO events (
            id, match_id, index, period, timestamp, minute, second, type,
            possession_team, play_pattern, team, player, position,
            location_x, location_y, is_outcome_success, raw_json
        ) VALUES %s
        ON CONFLICT (id) DO NOTHING;
    """

    with conn.cursor() as cur:
        execute_values(cur, insert_query, event_records, page_size=CHUNK_SIZE)
    conn.commit()

    return len(event_records)


def validate_ingestion_counts(conn):
    """
    Executes Step 1.3 row count assertions to verify Bronze layer completeness.
    """
    print("\n========================================================")
    print("           VALIDATING BRONZE LAYER ROW COUNTS           ")
    print("========================================================")
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM matches;")
        match_count = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM events;")
        event_count = cur.fetchone()[0]

        cur.execute("SELECT COUNT(DISTINCT match_id) FROM events;")
        distinct_event_matches = cur.fetchone()[0]

    print(f"Total Matches Ingested : {match_count:>10}  | Expected: 380")
    print(f"Distinct Matches Events : {distinct_event_matches:>10}  | Expected: 380")
    print(f"Total Events Ingested  : {event_count:>10}  | Expected: ~1,000,000+")
    print("--------------------------------------------------------")

    if match_count == 380 and distinct_event_matches == 380 and event_count > 900000:
        print(">> STATUS: PASSED - Full season ingestion successfully verified!")
    else:
        print(">> STATUS: INCOMPLETE - Some matches or events are missing.")
    print("========================================================\n")


def main():
    print("========================================================")
    print(" FOOTBALL ANALYTICS PLATFORM - BRONZE INGESTION ENGINE ")
    print(" Competition: Premier League 2015/16 (380 Matches)      ")
    print("========================================================")

    ensure_raw_directories()

    start_time = time.time()
    conn = get_db_connection()

    try:
        init_schema(conn)

        # 1. Ingest all 380 match summaries
        matches_data = ingest_all_matches(conn)
        total_matches = len(matches_data)

        # 2. Check for already completed matches (enables instant resumption)
        already_ingested = get_already_ingested_match_ids(conn)
        if already_ingested:
            print(f"Found {len(already_ingested)} matches already in database. Resuming remaining matches...\n")

        # 3. Stream and batch ingest events for each match
        total_events_loaded = 0
        for idx, m in enumerate(matches_data, start=1):
            match_id = m["match_id"]
            home = m.get("home_team", {}).get("home_team_name", "Home")
            away = m.get("away_team", {}).get("away_team_name", "Away")
            home_score = m.get("home_score", 0)
            away_score = m.get("away_score", 0)
            match_label = f"{home} {home_score} - {away_score} {away}"

            if match_id in already_ingested:
                print(f"[{idx:>3}/{total_matches}] (SKIPPED - Already Ingested) Match {match_id}: {match_label}")
                continue

            match_start = time.time()
            events_count = ingest_match_events(conn, match_id, match_label)
            match_duration = time.time() - match_start
            total_events_loaded += events_count

            elapsed = time.time() - start_time
            pct = (idx / total_matches) * 100
            print(f"[{idx:>3}/{total_matches}] ({pct:>5.1f}%) Ingested Match {match_id}: {match_label} | {events_count:>4} events ({match_duration:.2f}s)")

        total_duration = time.time() - start_time
        print(f"\nIngestion phase complete in {total_duration / 60:.2f} minutes.")

        # 4. Final verification assertions
        validate_ingestion_counts(conn)

    finally:
        conn.close()


if __name__ == "__main__":
    main()
