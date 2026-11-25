WITH matches AS (
    SELECT * FROM {{ ref('stg_matches') }}
)

SELECT
    match_id,
    match_date,
    match_week,
    stadium_name,
    referee_name,
    home_team_name,
    away_team_name,
    home_team_score,
    away_team_score,
    total_goals,
    match_result
FROM matches
