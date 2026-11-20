-- In a standard 20-team round-robin league (Premier League),
-- every single team plays exactly 38 matches (19 home, 19 away).
-- This test asserts complete league season coverage with no missing match data.
-- A dbt test passes when zero rows are returned.

SELECT
    team_id,
    team_name,
    total_matches_played
FROM {{ ref('dim_teams') }}
WHERE total_matches_played != 38
