WITH date_series AS (
    SELECT generate_series(
        '2015-08-08'::date,
        '2016-05-17'::date,
        '1 day'::interval
    )::date AS date_key
)

SELECT
    date_key AS date,
    EXTRACT(YEAR FROM date_key)::integer AS year,
    EXTRACT(MONTH FROM date_key)::integer AS month,
    TO_CHAR(date_key, 'TMMonth') AS month_name,
    TO_CHAR(date_key, 'Mon YYYY') AS month_year,
    EXTRACT(DAY FROM date_key)::integer AS day,
    TO_CHAR(date_key, 'TMDay') AS day_name,
    EXTRACT(DOW FROM date_key)::integer AS day_of_week,
    EXTRACT(QUARTER FROM date_key)::integer AS quarter,
    CASE WHEN EXTRACT(DOW FROM date_key) IN (0, 6) THEN TRUE ELSE FALSE END AS is_weekend
FROM date_series
