import math

from maps_service import get_route

MUSICIAN_FEE = 300
MUSICIAN_COUNT = 4
CAR_RENTAL = 150
SOUND_LIGHTS_RENTAL = 100
FUEL_LITERS_PER_100KM = 9
FUEL_PRICE_PER_LITER = 2.3
OTHER_COSTS = 30
ORIGINS = ["Jyväskylä", "Lappeenranta"]


def calculate_price(total_distance_km):
    musician_cost = MUSICIAN_FEE * MUSICIAN_COUNT
    travel_cost = total_distance_km * FUEL_LITERS_PER_100KM * FUEL_PRICE_PER_LITER / 100

    total = musician_cost + CAR_RENTAL + SOUND_LIGHTS_RENTAL + OTHER_COSTS + travel_cost
    exact = round(total, 2)
    return math.ceil(exact / 20) * 20


def estimate_for_city(event_city):
    total_one_way_km = 0
    for origin in ORIGINS:
        km, _hours = get_route(
            f"{origin}, Finland",
            f"{event_city}, Finland",
        )
        total_one_way_km += km
    total_distance_km = round(2 * total_one_way_km)
    return total_distance_km, calculate_price(total_distance_km)
