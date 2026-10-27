import psycopg

with psycopg.connect("dbname=inquiry_flow") as connection:
    with connection.cursor() as cursor:
        cursor.execute(
            """
            UPDATE inquiries
            SET processing_status = 'processed'
            WHERE inquiry_id = (
                SELECT inquiry_id
                FROM inquiries
                WHERE processing_status = 'pending'
                ORDER BY inquiry_id
                LIMIT 1
            )
            RETURNING inquiry_id, external_id, processing_status
            """
        )
        row = cursor.fetchone()

if row is None:
    print("No pending inquiries")
else:
    print(row[0], row[1], row[2])