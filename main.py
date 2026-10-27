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