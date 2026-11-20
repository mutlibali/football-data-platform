WITH events AS (
    SELECT * FROM {{ ref('stg_events') }}
    WHERE player_name IS NOT NULL
),

player_aggregates AS (
    SELECT
        player_name,
        team_name,
        position_name,
        COUNT(DISTINCT match_id)::integer AS matches_appeared,
        COUNT(event_id)::integer AS total_events_recorded,
        ROW_NUMBER() OVER (
            PARTITION BY player_name 
            ORDER BY COUNT(DISTINCT match_id) DESC, COUNT(event_id) DESC
        ) AS rank_order
    FROM events
    GROUP BY player_name, team_name, position_name
),

primary_profiles AS (
    SELECT
        DENSE_RANK() OVER (ORDER BY player_name)::integer AS player_id,
        player_name,
        team_name AS primary_team_name,
        position_name AS primary_position_name,
        matches_appeared,
        total_events_recorded
    FROM player_aggregates
    WHERE rank_order = 1
),

default_unknown_member AS (
    SELECT
        0::integer AS player_id,
        'Unknown Defender' AS player_name,
        'Unassigned' AS primary_team_name,
        'Unknown' AS primary_position_name,
        0::integer AS matches_appeared,
        0::integer AS total_events_recorded
),

unioned AS (
    SELECT * FROM primary_profiles
    UNION ALL
    SELECT * FROM default_unknown_member
)

SELECT * FROM unioned
ORDER BY player_id
