from fastapi import APIRouter
from psycopg.rows import dict_row

from database import connect

router = APIRouter()


@router.get("/status")
def get_status():
    with connect() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT processing_status AS status, COUNT(*) AS count
                FROM inquiries
                GROUP BY processing_status
                ORDER BY processing_status
                """
            )
            processing_rows = cursor.fetchall()
            cursor.execute(
                """
                SELECT COALESCE(q.quote_status, 'none') AS status, COUNT(*) AS count
                FROM inquiries i
                LEFT JOIN quotes q ON q.inquiry_id = i.inquiry_id
                GROUP BY 1
                ORDER BY CASE COALESCE(q.quote_status, 'none')
                    WHEN 'none' THEN 1
                    WHEN 'sent' THEN 2
                    WHEN 'accepted' THEN 3
                    WHEN 'rejected' THEN 4
                    ELSE 5
                END
                """
            )
            quote_rows = cursor.fetchall()
    return {
        "processing_status": processing_rows,
        "quote_status": quote_rows,
    }
