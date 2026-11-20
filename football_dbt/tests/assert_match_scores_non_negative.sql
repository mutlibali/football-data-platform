-- In professional football, match scores can never be negative.
-- This test asserts that both home and away scores are strictly non-negative.
-- A dbt test passes when zero rows are returned.

SELECT
    match_id,
    home_team_name,
    away_team_name,
    home_team_score,
    away_team_score
FROM {{ ref('dim_matches') }}
WHERE home_team_score < 0 OR away_team_score < 0
