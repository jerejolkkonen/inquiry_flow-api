from fastapi import APIRouter, HTTPException

from database import connect
from maps_service import get_route
from pricing import ORIGINS, calculate_price
from schemas import InquiryIn, QuoteUpdate, ReviewUpdate
from datetime import date

router = APIRouter()

def next_external_id(cursor):
    # The lock stops two simultaneous requests from getting the same number.
    cursor.execute("SELECT pg_advisory_xact_lock(1)")
    # Numbers 1-100 are reserved for the seed data.
    cursor.execute(
        """
        SELECT GREATEST(MAX(SUBSTRING(external_id FROM 5)::bigint), 100) + 1
        FROM inquiries
        WHERE external_id ~ '^inq-[0-9]+$'
        """
    )
    return f"inq-{cursor.fetchone()[0]:03d}"

@router.post("/inquiries")
def create_inquiry(inquiry: InquiryIn):
    with connect() as connection:
        with connection.cursor() as cursor:
            external_id = inquiry.external_id or next_external_id(cursor)
            cursor.execute(
                """
                INSERT INTO inquiries (external_id, raw_message, received_at)
                VALUES (%s, %s, %s)
                ON CONFLICT (external_id) DO NOTHING
                RETURNING inquiry_id, external_id, processing_status
                """,
                (external_id, inquiry.raw_message, inquiry.received_at),
            )
            row = cursor.fetchone()
    if row is None:
        raise HTTPException(status_code=409, detail="external_id already exists")
    return {
        "inquiry_id": row[0],
        "external_id": row[1],
        "processing_status": row[2],
    }

@router.get("/inquiries/{external_id}")
def get_inquiry(external_id: str):
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    i.inquiry_id,
                    i.external_id,
                    i.processing_status,
                    e.event_type,
                    e.event_city,
                    e.event_date,
                    e.guest_count,
                    e.first_name,
                    e.last_name,
                    p.total_distance_km,
                    p.estimated_price_eur,
                    q.quote_status,
                    q.offered_price_eur,
                    i.customer_id,
                    i.attempt_count,
                    i.raw_message,
                    i.last_error,
                    e.is_gig_inquiry
                FROM inquiries i
                LEFT JOIN inquiry_extractions e ON e.inquiry_id = i.inquiry_id
                LEFT JOIN price_estimates p on p.inquiry_id = i.inquiry_id
                LEFT JOIN quotes q ON q.inquiry_id = i.inquiry_id
                WHERE i.external_id = %s
                """,
                (external_id,),
            )
            row = cursor.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="inquiry not found")
    return {
        "inquiry_id": row[0],
        "external_id": row[1],
        "processing_status": row[2],
        "event_type": row[3],
        "event_city": row[4],
        "event_date": row[5],
        "guest_count": row[6],
        "first_name": row[7],
        "last_name": row[8],
        "total_distance_km": row[9],
        "estimated_price_eur": row[10],
        "quote_status": row[11],
        "offered_price_eur": row[12],
        "customer_id": row[13],
        "attempt_count": row[14],
        "raw_message": row[15],
        "last_error": row[16],
        "is_gig_inquiry": row[17],
    }

@router.get("/inquiries")
def list_inquiries(
    event_city: str | None = None,
    event_type: str | None = None,
    processing_status: str | None = None,
    limit: int = 20,
    offset: int= 0,
    sort: str = "inquiry_id",
    min_price: float | None = None,
    max_price: float | None = None,
    event_date_from: date | None = None,
    event_date_to: date | None = None,
    event_year: int | None = None,
    event_month: int | None = None,
    event_day: int | None = None,
    quote_status: str | None = None,
):
    conditions = []
    params = []
    if event_city is not None:
        conditions.append("LOWER(e.event_city) = LOWER(%s)")
        params.append(event_city)
    if event_type is not None:
        conditions.append("e.event_type = %s")
        params.append(event_type)
    if processing_status is not None:
        conditions.append("i.processing_status = %s")
        params.append(processing_status)
    if min_price is not None:
        conditions.append("p.estimated_price_eur >= %s")
        params.append(min_price)
    if max_price is not None:
        conditions.append("p.estimated_price_eur <= %s")
        params.append(max_price)
    if event_date_from is not None:
        conditions.append("e.event_date >= %s")
        params.append(event_date_from)
    if event_date_to is not None:
        conditions.append("e.event_date <= %s")
        params.append(event_date_to)
    if event_year is not None:
        conditions.append("EXTRACT(YEAR FROM e.event_date) = %s")
        params.append(event_year)
    if event_month is not None:
        conditions.append("EXTRACT(MONTH FROM e.event_date) = %s")
        params.append(event_month)
    if event_day is not None:
        conditions.append("EXTRACT(DAY FROM e.event_date) = %s")
        params.append(event_day)
    if quote_status == "none":
        conditions.append("q.quote_status IS NULL")
    elif quote_status is not None:
        conditions.append("q.quote_status = %s")
        params.append(quote_status)

    where = ""
    if conditions:
        where = "WHERE " + " AND ".join(conditions)
    params.append(limit)
    params.append(offset)
    sort_columns = {
        "inquiry_id": "i.inquiry_id",
        "received_at": "i.received_at",
        "event_date": "e.event_date",
        "estimated_price_eur": "p.estimated_price_eur",
    }
    order_by = sort_columns.get(sort, "i.inquiry_id")
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT
                    i.inquiry_id,
                    i.external_id,
                    i.processing_status,
                    e.event_type,
                    e.event_city,
                    e.event_date,
                    e.guest_count,
                    e.first_name,
                    e.last_name,
                    p.total_distance_km,
                    p.estimated_price_eur,
                    q.quote_status,
                    q.offered_price_eur,
                    i.customer_id,
                    i.attempt_count
                FROM inquiries i
                LEFT JOIN inquiry_extractions e ON e.inquiry_id = i.inquiry_id
                LEFT JOIN price_estimates p on p.inquiry_id = i.inquiry_id
                LEFT JOIN quotes q ON q.inquiry_id = i.inquiry_id
                {where}
                ORDER BY {order_by}, i.inquiry_id
                LIMIT %s OFFSET %s
                """,
                params,
            )
            rows = cursor.fetchall()
    return [
        {
            "inquiry_id": row[0],
            "external_id": row[1],
            "processing_status": row[2],
            "event_type": row[3],
            "event_city": row[4],
            "event_date": row[5],
            "guest_count": row[6],
            "first_name": row[7],
            "last_name": row[8],
            "total_distance_km": row[9],
            "estimated_price_eur": row[10],
            "quote_status": row[11],
            "offered_price_eur": row[12],
            "customer_id": row[13],
            "attempt_count": row[14],
        }
        for row in rows
    ]

@router.patch("/inquiries/{external_id}/quote")
def update_quote(external_id: str, quote: QuoteUpdate):
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO quotes (inquiry_id, quote_status, offered_price_eur)
                SELECT inquiry_id, %s, %s
                FROM inquiries
                WHERE external_id = %s
                ON CONFLICT (inquiry_id) DO UPDATE
                SET quote_status = EXCLUDED.quote_status,
                    offered_price_eur = EXCLUDED.offered_price_eur
                RETURNING quote_status, offered_price_eur
                """,
                (quote.quote_status, quote.offered_price_eur, external_id),
            )
            row = cursor.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="inquiry not found")
    return {
        "external_id": external_id,
        "quote_status": row[0],
        "offered_price_eur": row[1],
    }

def empty_to_none(value):
    if value is None:
        return None
    text = value.strip()
    return text or None

@router.patch("/inquiries/{external_id}/review")
def review_inquiry(external_id: str, review: ReviewUpdate):
    first_name = empty_to_none(review.first_name)
    last_name = empty_to_none(review.last_name)
    event_city = empty_to_none(review.event_city)
    guest_count = empty_to_none(review.guest_count)
    complete = (
        review.is_gig_inquiry
        and review.event_type is not None
        and review.event_date is not None
        and event_city is not None
        and first_name is not None
        and last_name is not None
    )
    status = "processed" if complete else "needs_review"

    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT inquiry_id, customer_id, processing_status
                FROM inquiries
                WHERE external_id = %s
                """,
                (external_id,),
            )
            inquiry = cursor.fetchone()
            if inquiry is None:
                raise HTTPException(status_code=404, detail="inquiry not found")
            inquiry_id, customer_id, processing_status = inquiry
            if processing_status != "needs_review":
                raise HTTPException(
                    status_code=409,
                    detail="inquiry is not waiting for review",
                )

            cursor.execute(
                """
                UPDATE inquiry_extractions
                SET is_gig_inquiry = %s,
                    event_type = %s,
                    event_date = %s,
                    event_city = %s,
                    guest_count = %s,
                    first_name = %s,
                    last_name = %s
                WHERE inquiry_id = %s
                """,
                (
                    review.is_gig_inquiry,
                    review.event_type,
                    review.event_date,
                    event_city,
                    guest_count,
                    first_name,
                    last_name,
                    inquiry_id,
                ),
            )

            if first_name is not None and last_name is not None:
                if customer_id is None:
                    cursor.execute(
                        """
                        INSERT INTO customers (first_name, last_name)
                        VALUES (%s, %s)
                        RETURNING customer_id
                        """,
                        (first_name, last_name),
                    )
                    customer_id = cursor.fetchone()[0]
                    cursor.execute(
                        """
                        UPDATE inquiries
                        SET customer_id = %s
                        WHERE inquiry_id = %s
                        """,
                        (customer_id, inquiry_id),
                    )
                else:
                    cursor.execute(
                        """
                        UPDATE customers
                        SET first_name = %s, last_name = %s
                        WHERE customer_id = %s
                        """,
                        (first_name, last_name, customer_id),
                    )

            price = None
            if complete:
                try:
                    total_one_way_km = 0
                    for origin in ORIGINS:
                        km, _hours = get_route(
                            f"{origin}, Finland",
                            f"{event_city}, Finland",
                        )
                        total_one_way_km += km
                    total_distance_km = round(2 * total_one_way_km, 1)
                    price = calculate_price(total_distance_km)
                except Exception:
                    raise HTTPException(
                        status_code=502,
                        detail="driving distance could not be calculated",
                    )
                cursor.execute(
                    """
                    INSERT INTO price_estimates (
                        inquiry_id, total_distance_km, estimated_price_eur
                    )
                    VALUES (%s, %s, %s)
                    ON CONFLICT (inquiry_id) DO UPDATE
                    SET total_distance_km = EXCLUDED.total_distance_km,
                        estimated_price_eur = EXCLUDED.estimated_price_eur
                    """,
                    (inquiry_id, total_distance_km, price),
                )

            cursor.execute(
                """
                UPDATE inquiries
                SET processing_status = %s,
                    last_error = NULL
                WHERE inquiry_id = %s
                """,
                (status, inquiry_id),
            )

    return {
        "external_id": external_id,
        "processing_status": status,
        "estimated_price_eur": price,
    }

@router.delete("/inquiries/{external_id}")
def delete_inquiry(external_id: str):
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT inquiry_id, customer_id
                FROM inquiries
                WHERE external_id = %s
                """,
                (external_id,),
            )
            inquiry = cursor.fetchone()
            if inquiry is None:
                raise HTTPException(status_code=404, detail="inquiry not found")
            inquiry_id, customer_id = inquiry
            for table in ("quotes", "price_estimates", "inquiry_extractions"):
                cursor.execute(
                    f"DELETE FROM {table} WHERE inquiry_id = %s",
                    (inquiry_id,),
                )
            cursor.execute(
                "DELETE FROM inquiries WHERE inquiry_id = %s",
                (inquiry_id,),
            )
            if customer_id is not None:
                cursor.execute(
                    """
                    DELETE FROM customers
                    WHERE customer_id = %s
                      AND NOT EXISTS (
                          SELECT 1 FROM inquiries WHERE customer_id = %s
                      )
                    """,
                    (customer_id, customer_id),
                )
    return {"external_id": external_id, "deleted": True}

@router.post("/inquiries/{external_id}/retry")
def retry_inquiry(external_id: str):
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT inquiry_id, customer_id, processing_status
                FROM inquiries
                WHERE external_id = %s
                """,
                (external_id,),
            )
            inquiry = cursor.fetchone()
            if inquiry is None or inquiry[2] != "failed":
                raise HTTPException(
                    status_code=404,
                    detail="inquiry cannot be returned to the queue",
                )
            inquiry_id, customer_id, _status = inquiry
            cursor.execute(
                "DELETE FROM price_estimates WHERE inquiry_id = %s",
                (inquiry_id,),
            )
            cursor.execute(
                "DELETE FROM inquiry_extractions WHERE inquiry_id = %s",
                (inquiry_id,),
            )
            cursor.execute(
                """
                UPDATE inquiries
                SET processing_status = 'pending',
                    customer_id = NULL,
                    attempt_count = 0,
                    last_error = NULL
                WHERE inquiry_id = %s
                RETURNING inquiry_id, external_id, processing_status, attempt_count
                """,
                (inquiry_id,),
            )
            row = cursor.fetchone()
            if customer_id is not None:
                cursor.execute(
                    """
                    DELETE FROM customers
                    WHERE customer_id = %s
                      AND NOT EXISTS (
                          SELECT 1 FROM inquiries WHERE customer_id = %s
                      )
                    """,
                    (customer_id, customer_id),
                )
    return {
        "inquiry_id": row[0],
        "external_id": row[1],
        "processing_status": row[2],
        "attempt_count": row[3],
    }