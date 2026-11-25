WITH events AS (
    SELECT * FROM {{ ref('stg_events') }}
)

SELECT
    event_id,
    match_id,
    event_index,
    period,
    timestamp,
    minute,
    second,
    event_type,
    team_name,
    player_name,
    position_name,
    location_x,
    location_y,
    is_successful,
    shot_xg,
    shot_outcome,
    card_type,
    is_assist,
    possession_team_name,
    play_pattern_name
FROM events
