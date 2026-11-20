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
)

SELECT * FROM primary_profiles
ORDER BY player_name
