from fastapi import APIRouter, HTTPException
from psycopg.rows import dict_row

from database import connect

router = APIRouter()


@router.get("/customers")
def list_customers():
    with connect() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT customer_id, first_name, last_name, created_at
                FROM customers
                ORDER BY customer_id
                """
            )
            return cursor.fetchall()


@router.get("/customers/{customer_id}/inquiries")
def list_customer_inquiries(customer_id: int):
    with connect() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT customer_id
                FROM customers
                WHERE customer_id = %s
                """,
                (customer_id,),
            )
            if cursor.fetchone() is None:
                raise HTTPException(status_code=404, detail="customer not found")
            cursor.execute(
                """
                SELECT
                    i.customer_id,
                    i.inquiry_id,
                    i.external_id,
                    i.processing_status,
                    e.event_type,
                    e.event_city,
                    e.event_date,
                    p.estimated_price_eur
                FROM inquiries i
                LEFT JOIN inquiry_extractions e ON e.inquiry_id = i.inquiry_id
                LEFT JOIN price_estimates p ON p.inquiry_id = i.inquiry_id
                WHERE i.customer_id = %s
                ORDER BY i.inquiry_id
                """,
                (customer_id,),
            )
            return cursor.fetchall()
