import json
from pathlib import Path

import psycopg

inquiries = json.loads(Path("data/seed/inquiries.json").read_text(encoding="utf-8"))

with psycopg.connect("dbname=inquiry_flow") as connection:
    with connection.cursor() as cursor:
        inserted = 0
        for inquiry in inquiries:
            cursor.execute(
                """
                INSERT INTO inquiries (external_id, raw_message, received_at)
                VALUES (%s, %s, %s)
                ON CONFLICT (external_id) DO NOTHING
                """,
                (inquiry["external_id"], inquiry["raw_message"], inquiry["received_at"]),
            )
            inserted += cursor.rowcount
        print(f"Inserted {inserted} new inquiries")