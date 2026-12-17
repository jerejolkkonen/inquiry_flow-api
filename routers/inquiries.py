from fastapi import APIRouter, HTTPException

from database import connect
from schemas import InquiryIn, QuoteUpdate
from datetime import date

router = APIRouter()

@router.post("/inquiries")
def create_inquiry(inquiry: InquiryIn):
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO inquiries (external_id, raw_message, received_at)
                VALUES (%s, %s, %s)
                ON CONFLICT (external_id) DO NOTHING
                RETURNING inquiry_id, external_id, processing_status
                """,
                (inquiry.external_id, inquiry.raw_message, inquiry.received_at),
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
                    i.attempt_count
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

@router.post("/inquiries/{external_id}/retry")
def retry_inquiry(external_id: str):
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE inquiries
                SET processing_status = 'pending',
                    attempt_count = 0,
                    last_error = NULL
                WHERE external_id = %s
                  AND processing_status = 'failed'
                RETURNING inquiry_id, external_id, processing_status, attempt_count
                """,
                (external_id,),
            )
            row = cursor.fetchone()
    if row is None:
        raise HTTPException(
            status_code=404,
            detail="failed inquiry not found",
        )
    return {
        "inquiry_id": row[0],
        "external_id": row[1],
        "processing_status": row[2],
        "attempt_count": row[3],
    }