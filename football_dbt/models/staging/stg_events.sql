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
        raw_json->'related_events' AS related_events,
        raw_json
    FROM source
)

SELECT * FROM renamed
