import json
import psycopg2

DB_PARAMS = {
    "dbname": "football_db",
    "user": "postgres",
    "password": "postgres",
    "host": "localhost",
    "port": "5432"
}

MATCH_ID = 3754217

def resolve_take_ons():
    conn = psycopg2.connect(**DB_PARAMS)
    cur = conn.cursor()

    # 1. Apply schema V2 (create take_ons table if not exists)
    with open("schema_v2.sql", "r") as f:
        cur.execute(f.read())
    conn.commit()

    # 2. Fetch all Dribble events for the match
    cur.execute("""
        SELECT id, match_id, period, minute, second, player, team, location_x, location_y, is_outcome_success, raw_json
        FROM events
        WHERE match_id = %s AND type = 'Dribble';
    """, (MATCH_ID,))
    
    dribbles = cur.fetchall()

    resolved_records = []
    
    # Fast lookup dictionary of all events by UUID in this match
    cur.execute("SELECT id, player, type FROM events WHERE match_id = %s;", (MATCH_ID,))
    event_map = {str(row[0]): {"player": row[1], "type": row[2]} for row in cur.fetchall()}

    for d in dribbles:
        dribble_id = str(d[0])
        match_id = d[1]
        period = d[2]
        minute = d[3]
        second = d[4]
        attacker = d[5]
        team = d[6]
        loc_x = d[7]
        loc_y = d[8]
        is_successful = d[9]
        raw_evt = d[10]

        related_ids = raw_evt.get("related_events", [])
        defender_name = "Unknown Defender"

        # Search related events graph for Dribbled Past or Duel target defender
        for rel_id in related_ids:
            if rel_id in event_map:
                rel_type = event_map[rel_id]["type"]
                if rel_type in ["Dribbled Past", "Duel"]:
                    defender_name = event_map[rel_id]["player"]
                    break

        resolved_records.append((
            dribble_id, match_id, period, minute, second,
            attacker, defender_name, team, loc_x, loc_y, is_successful
        ))

    # Insert into take_ons table
    insert_query = """
        INSERT INTO take_ons (
            dribble_event_id, match_id, period, minute, second,
            attacker_name, defender_name, team_name, location_x, location_y, is_successful
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (dribble_event_id) DO UPDATE SET
            defender_name = EXCLUDED.defender_name,
            is_successful = EXCLUDED.is_successful;
    """

    for record in resolved_records:
        cur.execute(insert_query, record)
        
    conn.commit()
    print(f"Successfully resolved and inserted {len(resolved_records)} 1v1 take-ons into 'take_ons' table!")

    cur.close()
    conn.close()

if __name__ == "__main__":
    resolve_take_ons()
