from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
import json
import random

helsinki = ZoneInfo("Europe/Helsinki")
start = datetime(2026, 1, 6, tzinfo=helsinki)
end = datetime(2026, 10, 24, 20, tzinfo=helsinki)

first_names = [
    "Maija",
    "Antti",
    "Laura",
    "Juha",
    "Sari",
    "Petri",
    "Emilia",
    "Mika",
    "Hanna",
    "Tommi",
    "Riikka",
    "Jari",
    "Noora",
    "Pekka",
    "Veera",
    "Sami",
    "Iida",
    "Kalle",
    "Anna",
    "Marko",
]
surnames = [
    "Korhonen",
    "Virtanen",
    "Nieminen",
    "Mäkinen",
    "Laine",
    "Heikkinen",
    "Koskinen",
    "Lehtinen",
    "Saarinen",
    "Aalto",
    "Salminen",
    "Hämäläinen",
    "Lahtinen",
    "Rantanen",
    "Lehto",
]
specific_events = ["häät", "syntymäpäivät", "yritysjuhlat", "valmistujaiset"]
other_events = ["polttarit", "pikkujoulut", "ristiäiset", "läksiäiset", "luokkakokous"]
cities = ["Helsingissä", "Jyväskylässä", "Tampereella", "Turussa", "Oulussa", "Lahdessa", "Lappeenrannassa", "Joensuussa", "Keuruulla"]
guest_counts = [30, 40, 50, 60, 80, 100, 120, 150, 200]

def choose_event_type():
    if random.random() < 0.2:
        return random.choice(other_events)
    return random.choice(specific_events)


def random_received_at():
    while True:
        total_seconds = int((end - start).total_seconds())
        offset = random.randrange(total_seconds)
        moment = start + timedelta(seconds=offset)
        if moment.weekday() >= 5 and random.random() < 0.7:
            continue
        if 9 <= moment.hour < 20:
            return moment


def build_message(name, event_type, event_date, city, guest_count):
    when = None
    if event_date:
        when = f"{event_date.day}.{event_date.month}.{event_date.year}"
    style = random.randrange(4)

    if style == 0:
        if when and city:
            detail = f"Meillä on {event_type} {city} {when}, ja vieraita tulee noin {guest_count}."
        elif when:
            detail = f"Meillä on {event_type} {when}, ja vieraita tulee noin {guest_count}. Kaupunkia en vielä tiedä."
        elif city:
            detail = f"Meillä on {event_type} {city}, ja vieraita tulee noin {guest_count}. Päivää ei ole vielä päätetty."
        else:
            detail = f"Meillä on {event_type}, ja vieraita tulee noin {guest_count}. Päivä ja kaupunki ovat vielä auki."
        return f"Hei! Olen {name}. {detail} Haluaisimme bilebändin soittamaan."

    if style == 1:
        if when and city:
            detail = f"Etsimme bändiä: {event_type}, {city}, {when}. Vieraita on noin {guest_count}."
        elif when:
            detail = f"Etsimme bändiä {when}. Kyseessä on {event_type} ja vieraita on noin {guest_count}. Paikka on vielä auki."
        elif city:
            detail = f"Etsimme bändiä {city}. Kyseessä on {event_type} ja vieraita on noin {guest_count}. Päivä puuttuu vielä."
        else:
            detail = f"Etsimme bändiä tilaisuuteen {event_type}, vieraita noin {guest_count}. Aika ja paikka ovat vielä auki."
        return f"Moi! Täällä {name}. {detail}"

    if style == 2:
        if when and city:
            detail = f"Onnistuisiko keikka {when} {city}? Tilaisuus on {event_type} ja paikalla olisi noin {guest_count} vierasta."
        elif when:
            detail = f"Onnistuisiko keikka {when}? Tilaisuus on {event_type} ja vieraita olisi noin {guest_count}. Kaupunkia en osaa vielä sanoa."
        elif city:
            detail = f"Onnistuisiko keikka {city}? Tilaisuus on {event_type} ja vieraita olisi noin {guest_count}. Päivämäärää ei ole lukittu."
        else:
            detail = f"Kysyisin bändiä tilaisuuteen {event_type}, vieraita noin {guest_count}. Päivä ja kaupunki selviävät myöhemmin."
        return f"Hei, olen {name}. {detail}"

    if when and city:
        detail = f"Tarvitsemme bilebändin {city} {when}. Juhla on {event_type}, ja väkeä tulee noin {guest_count}."
    elif when:
        detail = f"Tarvitsemme bilebändin {when}. Juhla on {event_type}, ja väkeä tulee noin {guest_count}. Kaupunki tarkentuu myöhemmin."
    elif city:
        detail = f"Tarvitsemme bilebändin {city}. Juhla on {event_type}, ja väkeä tulee noin {guest_count}. Ajankohta ei ole vielä varma."
    else:
        detail = f"Tarvitsemme bilebändin. Juhla on {event_type}, ja väkeä tulee noin {guest_count}. Ajankohta ja kaupunki puuttuvat vielä."
    return f"Hyvää päivää, {name} tässä. {detail}"

if __name__ == "__main__":
    random.seed(42)
    received_times = sorted(random_received_at() for _ in range(100))
    planned = []
    for number, received_at in enumerate(received_times, start=1):
        external_id = f"inq-{number:03d}"
        if random.random() < 0.1:
            event_date = None
        else:
            weeks = random.randint(3, 26)
            event_date = (received_at + timedelta(weeks=weeks)).date()
        planned.append((external_id, received_at, event_date))

    inquiries = []
    for external_id, received_at, event_date in planned:
        city = None if random.random() < 0.1 else random.choice(cities)
        full_name = f"{random.choice(first_names)} {random.choice(surnames)}"
        message = build_message(
            full_name,
            choose_event_type(),
            event_date,
            city,
            random.choice(guest_counts),
        )
        inquiries.append(
            {
                "external_id": external_id,
                "received_at": received_at.isoformat(timespec="seconds"),
                "raw_message": message,
            }
        )

    output_path = Path(__file__).resolve().parents[1] / "data" / "seed" / "inquiries.json"
    output_path.write_text(
        json.dumps(inquiries, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(inquiries)} inquiries to {output_path}")