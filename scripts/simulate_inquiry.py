import random
import argparse
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import requests

import generate_seed


parser = argparse.ArgumentParser()
parser.add_argument("count", type=int, choices=range(1, 11))
count = parser.parse_args().count

helsinki = ZoneInfo("Europe/Helsinki")
received_at = datetime.now(helsinki).replace(microsecond=0)
stamp = datetime.now(ZoneInfo("UTC")).strftime("%Y%m%d%H%M%S")

for index in range(1, count + 1):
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
        "http://127.0.0.1:8000/inquiries",
        json={
            "external_id": f"inq-sim-{stamp}-{index}",
            "received_at": received_at.isoformat(timespec="seconds"),
            "raw_message": message,
        },
    )
    print(response.status_code)
    print(response.json())
    print(message)