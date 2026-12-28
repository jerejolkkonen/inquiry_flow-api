-- Existing databases only. A new database created from sql/create_tables.sql
-- already has these types and constraints.

UPDATE price_estimates
SET total_distance_km = ROUND(total_distance_km);

ALTER TABLE price_estimates
ALTER COLUMN total_distance_km TYPE integer
USING ROUND(total_distance_km)::integer;

DELETE FROM quotes
WHERE quote_status NOT IN ('sent', 'accepted', 'rejected');

ALTER TABLE quotes
DROP CONSTRAINT quotes_quote_status_check;

ALTER TABLE quotes
ALTER COLUMN quote_status DROP DEFAULT;

ALTER TABLE quotes
ADD CONSTRAINT quotes_quote_status_check CHECK (
    quote_status IN ('sent', 'accepted', 'rejected')
);
