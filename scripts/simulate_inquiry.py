import sys
from datetime import datetime, timezone

import requests

if len(sys.argv) != 2:
    print("Usage: python scripts/simulate_inquiry.py COUNT")
    sys.exit(1)

try:
    count = int(sys.argv[1])
except ValueError:
    print("Count must be a whole number from 1 to 10")
    sys.exit(1)

if not 1 <= count <= 10:
    print("Count must be a whole number from 1 to 10")
    sys.exit(1)

stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")

for index in range(1, count + 1):
    response = requests.post(
        "http://127.0.0.1:8000/inquiries",
        json={
            "external_id": f"inq-sim-{stamp}-{index}",
            "received_at": "2026-12-02T09:00:00+02:00",
            "raw_message": (
                "Moi! Täällä Matti Meikäläinen. Tarvitsemme bilebändin "
                "Helsingissä 15.6.2027. Juhla on häät, ja väkeä tulee noin 80."
            ),
        },
    )
    print(response.status_code)
    print(response.json())