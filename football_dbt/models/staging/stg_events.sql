WITH source AS (
    SELECT * FROM {{ source('raw_football', 'events') }}
),

renamed AS (
    SELECT
        id AS event_id,
        match_id::integer AS match_id,
        index::integer AS event_index,
        period::integer AS period,
        timestamp,
        minute::integer AS minute,
        second::integer AS second,
        TRIM(type) AS event_type,
        TRIM(possession_team) AS possession_team_name,
        TRIM(play_pattern) AS play_pattern_name,
        TRIM(team) AS team_name,
        TRIM(player) AS player_name,
        TRIM(position) AS position_name,
        ROUND(location_x::numeric, 2)::float AS location_x,
        ROUND(location_y::numeric, 2)::float AS location_y,
        is_outcome_success,
        COALESCE(is_outcome_success, FALSE) AS is_successful,
        ROUND((raw_json->'shot'->>'statsbomb_xg')::numeric, 4)::float AS shot_xg,
        TRIM(raw_json->'shot'->'outcome'->>'name') AS shot_outcome,
        TRIM(COALESCE(raw_json->'foul_committed'->'card'->>'name', raw_json->'bad_behaviour'->'card'->>'name')) AS card_type,
        COALESCE((raw_json->'pass'->>'goal_assist')::boolean, FALSE) AS is_assist,
        raw_json->'related_events' AS related_events,
        raw_json
    FROM source
)

SELECT * FROM renamed
