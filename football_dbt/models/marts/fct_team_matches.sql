WITH matches AS (
    SELECT * FROM {{ ref('stg_matches') }}
),

home_team_matches AS (
    SELECT
        match_id,
        match_date,
        match_week,
        home_team_name AS team_name,
        away_team_name AS opponent_name,
        'Home' AS venue,
        home_team_score AS goals_for,
        away_team_score AS goals_against,
        CASE
            WHEN home_team_score > away_team_score THEN 'W'
            WHEN home_team_score = away_team_score THEN 'D'
            ELSE 'L'
        END AS result,
        CASE
            WHEN home_team_score > away_team_score THEN 3
            WHEN home_team_score = away_team_score THEN 1
            ELSE 0
        END AS points
    FROM matches
),

away_team_matches AS (
    SELECT
        match_id,
        match_date,
        match_week,
        away_team_name AS team_name,
        home_team_name AS opponent_name,
        'Away' AS venue,
        away_team_score AS goals_for,
        home_team_score AS goals_against,
        CASE
            WHEN away_team_score > home_team_score THEN 'W'
            WHEN away_team_score = home_team_score THEN 'D'
            ELSE 'L'
        END AS result,
        CASE
            WHEN away_team_score > home_team_score THEN 3
            WHEN away_team_score = home_team_score THEN 1
            ELSE 0
        END AS points
    FROM matches
),

unioned AS (
    SELECT * FROM home_team_matches
    UNION ALL
    SELECT * FROM away_team_matches
)

SELECT * FROM unioned
