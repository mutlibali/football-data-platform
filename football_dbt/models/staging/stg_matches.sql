WITH source AS (
    SELECT * FROM {{ source('raw_football', 'matches') }}
),

renamed AS (
    SELECT
        match_id,
        match_date::date AS match_date,
        match_week::integer AS match_week,
        TRIM(stadium_name) AS stadium_name,
        TRIM(referee_name) AS referee_name,
        TRIM(home_team) AS home_team_name,
        TRIM(away_team) AS away_team_name,
        home_score::integer AS home_team_score,
        away_score::integer AS away_team_score,
        (home_score + away_score)::integer AS total_goals,
        CASE
            WHEN home_score > away_score THEN 'home_win'
            WHEN away_score > home_score THEN 'away_win'
            ELSE 'draw'
        END AS match_result
    FROM source
)

SELECT * FROM renamed
