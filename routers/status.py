from fastapi import APIRouter

from database import connect

router = APIRouter()

@router.get("/status")
def get_status():
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT processing_status, COUNT(*)
                FROM inquiries
                GROUP BY processing_status
                ORDER BY processing_status
                """
            )
            processing_rows = cursor.fetchall()
            cursor.execute(
                """
                SELECT COALESCE(q.quote_status, 'none') AS quote_status, COUNT(*)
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
        "processing_status": [
            {"status": row[0], "count": row[1]}
            for row in processing_rows
        ],
        "quote_status": [
            {"status": row[0], "count": row[1]}
            for row in quote_rows
        ],
    }
