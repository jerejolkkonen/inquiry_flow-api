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
            rows = cursor.fetchall()
    return {
        "processing_status": [
            {"status": row[0], "count": row[1]}
            for row in rows
        ]
    }
