-- In StatsBomb football telemetry, standard pitch dimensions are 120 x 80 yards.
-- With touchline, corner quadrant, and goal-line buffers, coordinates can extend up to ~125 x 85.
-- This test asserts that all spatial events fall within valid pitch boundaries.
-- A dbt test passes when zero rows are returned.

SELECT
    event_id,
    match_id,
    event_type,
    location_x,
    location_y
FROM {{ ref('fct_events') }}
WHERE location_x IS NOT NULL
  AND location_y IS NOT NULL
  AND (
      location_x < 0.0 OR location_x > 125.0
      OR location_y < 0.0 OR location_y > 85.0
  )
