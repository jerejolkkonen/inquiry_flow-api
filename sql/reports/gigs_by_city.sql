SELECT
    COALESCE(event_city, 'Total') AS event_city,
    gigs
FROM (
    SELECT e.event_city, COUNT(*) AS gigs
    FROM inquiries i
    JOIN inquiry_extractions e ON e.inquiry_id = i.inquiry_id
    JOIN price_estimates p ON p.inquiry_id = i.inquiry_id
    GROUP BY ROLLUP(e.event_city)
) counts
ORDER BY counts.event_city IS NULL, gigs DESC, counts.event_city;