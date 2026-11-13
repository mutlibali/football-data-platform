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

MATCH_ID = 3754217
MATCHES_URL = "https://raw.githubusercontent.com/statsbomb/open-data/master/data/matches/2/27.json"
EVENTS_URL = f"https://raw.githubusercontent.com/statsbomb/open-data/master/data/events/{MATCH_ID}.json"

def get_db_connection():
    return psycopg2.connect(**DB_PARAMS)

def init_schema(conn):
    with open("schema.sql", "r") as f:
        schema_sql = f.read()
    with conn.cursor() as cur:
        cur.execute(schema_sql)
    conn.commit()
    print("Schema initialized successfully.")

def ingest_match(conn):
    resp = requests.get(MATCHES_URL)
    matches_data = resp.json()
    
    match_obj = next((m for m in matches_data if m["match_id"] == MATCH_ID), None)
    if not match_obj:
        raise ValueError(f"Match {MATCH_ID} not found in competition data")

    match_record = (
        match_obj["match_id"],
        match_obj["match_date"],
        match_obj["home_team"]["home_team_name"],
        match_obj["away_team"]["away_team_name"],
        match_obj["home_score"],
        match_obj["away_score"]
    )

    query = """
        INSERT INTO matches (match_id, match_date, home_team, away_team, home_score, away_score)
        VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (match_id) DO UPDATE SET
            match_date = EXCLUDED.match_date,
            home_team = EXCLUDED.home_team,
            away_team = EXCLUDED.away_team,
            home_score = EXCLUDED.home_score,
            away_score = EXCLUDED.away_score;
    """
    
    with conn.cursor() as cur:
        cur.execute(query, match_record)
    conn.commit()
    print(f"Ingested Match {MATCH_ID}: {match_record[2]} {match_record[4]} - {match_record[5]} {match_record[3]}")

def determine_outcome(event):
    """
    Implements [DEC-006]: Explicit Normalization of Implicit Outcome Signals.
    Returns True/False for events with outcome concepts, or None if inapplicable.
    """
    type_name = event["type"]["name"]
    type_key = type_name.lower().replace(" ", "_")

    # Event types that have outcome definitions
    action_dict = event.get(type_key)
    if not action_dict and type_name in event:
        action_dict = event[type_name]

    if action_dict and isinstance(action_dict, dict):
        if "outcome" not in action_dict:
            # Implicit outcome rule: absence of outcome key implies success
            return True
        else:
            outcome_name = action_dict["outcome"].get("name", "")
            return outcome_name in ["Complete", "Won", "Goal", "Success", "Scored"]
    
    return None

def ingest_events(conn):
    resp = requests.get(EVENTS_URL)
    events_data = resp.json()

    event_records = []
    for event in events_data:
        location = event.get("location")
        loc_x = location[0] if location and len(location) >= 2 else None
        loc_y = location[1] if location and len(location) >= 2 else None

        record = (
            event["id"],
            MATCH_ID,
            event.get("index"),
            event.get("period"),
            event.get("timestamp"),
            event.get("minute"),
            event.get("second"),
            event["type"]["name"],
            event.get("possession_team", {}).get("name"),
            event.get("play_pattern", {}).get("name"),
            event.get("team", {}).get("name"),
            event.get("player", {}).get("name"),
            event.get("position", {}).get("name"),
            loc_x,
            loc_y,
            determine_outcome(event),
            json.dumps(event)
        )
        event_records.append(record)

    query = """
        INSERT INTO events (
            id, match_id, index, period, timestamp, minute, second, type,
            possession_team, play_pattern, team, player, position,
            location_x, location_y, is_outcome_success, raw_json
        ) VALUES %s
        ON CONFLICT (id) DO NOTHING;
    """

    with conn.cursor() as cur:
        execute_values(cur, query, event_records)
    conn.commit()
    print(f"Ingested {len(event_records)} events for Match {MATCH_ID}.")

def main():
    conn = get_db_connection()
    try:
        init_schema(conn)
        ingest_match(conn)
        ingest_events(conn)
    finally:
        conn.close()

if __name__ == "__main__":
    main()
