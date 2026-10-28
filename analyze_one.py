import psycopg

from ai_service import analyze_message

with psycopg.connect("dbname=inquiry_flow") as connection:
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT raw_message
            FROM inquiries
            WHERE external_id = 'inq-003'
            """
        )
        raw_message = cursor.fetchone()[0]

print(analyze_message(raw_message))