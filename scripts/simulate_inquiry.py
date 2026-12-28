import argparse
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
for path in (ROOT, SCRIPTS):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import generate_seed
from settings import API_URL, REQUEST_TIMEOUT

parser = argparse.ArgumentParser()
parser.add_argument("count", type=int, choices=range(1, 11))
count = parser.parse_args().count

helsinki = ZoneInfo("Europe/Helsinki")
received_at = datetime.now(helsinki).replace(microsecond=0)

for _ in range(count):
    full_name = (
        f"{random.choice(generate_seed.first_names)} "
        f"{random.choice(generate_seed.surnames)}"
    )
    event_date = (received_at + timedelta(weeks=random.randint(3, 26))).date()
    message = generate_seed.build_message(
        full_name,
        generate_seed.choose_event_type(),
        event_date,
        random.choice(generate_seed.cities),
        random.choice(generate_seed.guest_counts),
    )
    response = requests.post(
        f"{API_URL}/inquiries",
        json={
            "received_at": received_at.isoformat(timespec="seconds"),
            "raw_message": message,
        },
        timeout=REQUEST_TIMEOUT,
    )
    print(response.status_code)
    print(response.json())
    print(message)
