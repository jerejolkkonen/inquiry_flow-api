import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from database import connect

SEED_PATH = ROOT / "data" / "seed" / "inquiries.json"
inquiries = json.loads(SEED_PATH.read_text(encoding="utf-8"))

with connect() as connection:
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
