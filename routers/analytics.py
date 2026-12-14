from fastapi import APIRouter

from database import connect

router = APIRouter()

@router.get("/analytics/gigs-by-city")
def gigs_by_city():
    with connect() as connection:
        with connection.cursor() as cursor:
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
            rows = cursor.fetchall()
    return [
        {"event_city": row[0], "gigs": row[1]}
        for row in rows
    ]

@router.get("/analytics/price-summary")
def price_summary():
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    COUNT(*),
                    ROUND(AVG(estimated_price_eur), 2),
                    ROUND(SUM(estimated_price_eur), 2)
                FROM price_estimates
                """
            )
            row = cursor.fetchone()
    return {
        "priced_gigs": row[0],
        "average_price_eur": row[1],
        "total_price_eur": row[2],
    }

@router.get("/analytics/gigs-by-event-type")
def gigs_by_event_type():
    with connect() as connection:
        with connection.cursor() as cursor:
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
            rows = cursor.fetchall()
    return [
        {"event_type": row[0], "gigs": row[1]}
        for row in rows
    ]

@router.get("/analytics/inquiries-by-month")
def inquiries_by_month():
    with connect() as connection:
        with connection.cursor() as cursor:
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
            rows = cursor.fetchall()
    return [
        {"month": row[0], "inquiries": row[1]}
        for row in rows
    ]

@router.get("/analytics/acceptance-rate")
def acceptance_rate():
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    COUNT(*) FILTER (WHERE quote_status = 'accepted'),
                    COUNT(*) FILTER (WHERE quote_status = 'rejected')
                FROM quotes
                """
            )
            accepted, rejected = cursor.fetchone()
    decided = accepted + rejected
    rate = None if decided == 0 else round(accepted / decided, 2)
    return {
        "accepted": accepted,
        "rejected": rejected,
        "acceptance_rate": rate,
    }