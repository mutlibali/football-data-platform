WITH matches AS (
    SELECT * FROM {{ ref('stg_matches') }}
),

home_teams AS (
    SELECT
        home_team_name AS team_name,
        match_id,
        home_team_score AS goals_scored,
        away_team_score AS goals_conceded,
        CASE WHEN match_result = 'home_win' THEN 1 ELSE 0 END AS win,
        CASE WHEN match_result = 'draw' THEN 1 ELSE 0 END AS draw,
        CASE WHEN match_result = 'away_win' THEN 1 ELSE 0 END AS loss,
        1 AS is_home
    FROM matches
),

away_teams AS (
    SELECT
        away_team_name AS team_name,
        match_id,
        away_team_score AS goals_scored,
        home_team_score AS goals_conceded,
        CASE WHEN match_result = 'away_win' THEN 1 ELSE 0 END AS win,
        CASE WHEN match_result = 'draw' THEN 1 ELSE 0 END AS draw,
        CASE WHEN match_result = 'home_win' THEN 1 ELSE 0 END AS loss,
        0 AS is_home
    FROM matches
),

unioned AS (
    SELECT * FROM home_teams
    UNION ALL
    SELECT * FROM away_teams
),

aggregated AS (
    SELECT
        DENSE_RANK() OVER (ORDER BY team_name)::integer AS team_id,
        team_name,
        COUNT(DISTINCT match_id)::integer AS total_matches_played,
        SUM(is_home)::integer AS home_matches_played,
        (COUNT(DISTINCT match_id) - SUM(is_home))::integer AS away_matches_played,
        SUM(win)::integer AS total_wins,
        SUM(draw)::integer AS total_draws,
        SUM(loss)::integer AS total_losses,
        SUM(goals_scored)::integer AS total_goals_scored,
        SUM(goals_conceded)::integer AS total_goals_conceded,
        (SUM(goals_scored) - SUM(goals_conceded))::integer AS goal_difference,
        (SUM(win) * 3 + SUM(draw))::integer AS total_points
    FROM unioned
    GROUP BY team_name
)

SELECT * FROM aggregated
ORDER BY total_points DESC, goal_difference DESC
