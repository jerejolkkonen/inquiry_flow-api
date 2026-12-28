from fastapi import APIRouter
from psycopg.rows import dict_row

from database import connect

router = APIRouter()


@router.get("/analytics/gigs-by-city")
def gigs_by_city():
    with connect() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT e.event_city, COUNT(*) AS gigs
                FROM inquiries i
                JOIN inquiry_extractions e ON e.inquiry_id = i.inquiry_id
                JOIN price_estimates p ON p.inquiry_id = i.inquiry_id
                GROUP BY e.event_city
                ORDER BY gigs DESC, e.event_city
                """
            )
            return cursor.fetchall()


@router.get("/analytics/price-summary")
def price_summary():
    with connect() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT
                    COUNT(*) AS priced_gigs,
                    ROUND(AVG(estimated_price_eur), 2) AS average_price_eur,
                    ROUND(SUM(estimated_price_eur), 2) AS total_price_eur
                FROM price_estimates
                """
            )
            return cursor.fetchone()


@router.get("/analytics/gigs-by-event-type")
def gigs_by_event_type():
    with connect() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT e.event_type, COUNT(*) AS gigs
                FROM inquiries i
                JOIN inquiry_extractions e ON e.inquiry_id = i.inquiry_id
                JOIN price_estimates p ON p.inquiry_id = i.inquiry_id
                GROUP BY e.event_type
                ORDER BY gigs DESC, e.event_type
                """
            )
            return cursor.fetchall()


@router.get("/analytics/inquiries-by-month")
def inquiries_by_month():
    with connect() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT
                    COALESCE(to_char(month, 'YYYY-MM'), 'Total') AS month,
                    inquiries
                FROM (
                    SELECT
                        date_trunc('month', received_at) AS month,
                        COUNT(*) AS inquiries
                    FROM inquiries
                    GROUP BY ROLLUP(month)
                ) counts
                ORDER BY counts.month IS NULL, counts.month
                """
            )
            return cursor.fetchall()
