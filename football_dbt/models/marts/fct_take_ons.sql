WITH dribbles AS (
    SELECT
        event_id AS dribble_event_id,
        match_id,
        period,
        minute,
        second,
        player_name AS attacker_name,
        team_name,
        location_x,
        location_y,
        is_successful,
        related_events
    FROM {{ ref('stg_events') }}
    WHERE event_type = 'Dribble'
),

unnested_related AS (
    SELECT
        d.dribble_event_id,
        rel.related_id::uuid AS related_event_id
    FROM dribbles d
    CROSS JOIN LATERAL jsonb_array_elements_text(d.related_events) AS rel(related_id)
    WHERE d.related_events IS NOT NULL
),

matched_defenders AS (
    SELECT
        u.dribble_event_id,
        e.player_name AS defender_name,
        ROW_NUMBER() OVER (
            PARTITION BY u.dribble_event_id
            ORDER BY 
                CASE 
                    WHEN e.event_type = 'Dribbled Past' THEN 1
                    WHEN e.event_type = 'Duel' THEN 2
                    ELSE 3
                END
        ) AS rank_order
    FROM unnested_related u
    JOIN {{ ref('stg_events') }} e 
        ON u.related_event_id = e.event_id
       AND e.event_type IN ('Dribbled Past', 'Duel')
),

primary_defenders AS (
    SELECT
        dribble_event_id,
        defender_name
    FROM matched_defenders
    WHERE rank_order = 1
),

final AS (
    SELECT
        d.dribble_event_id,
        d.match_id,
        d.period,
        d.minute,
        d.second,
        d.attacker_name,
        COALESCE(p.defender_name, 'Unknown Defender') AS defender_name,
        d.team_name,
        d.location_x,
        d.location_y,
        d.is_successful
    FROM dribbles d
    LEFT JOIN primary_defenders p ON d.dribble_event_id = p.dribble_event_id
)

SELECT * FROM final
