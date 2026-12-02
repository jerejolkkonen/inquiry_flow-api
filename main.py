from datetime import datetime

import psycopg
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()

class InquiryIn(BaseModel):
    external_id: str
    received_at: datetime
    raw_message: str

@app.post("/inquiries")
def create_inquiry(inquiry: InquiryIn):
    with psycopg.connect("dbname=inquiry_flow") as connection:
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

@app.get("/inquiries/{external_id}")
def get_inquiry(external_id: str):
    with psycopg.connect("dbname=inquiry_flow") as connection:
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