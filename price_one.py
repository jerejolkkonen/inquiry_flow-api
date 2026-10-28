import psycopg

from maps_service import get_route
from pricing import calculate_price, ORIGINS

with psycopg.connect("dbname=inquiry_flow") as connection:
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT i.inquiry_id, e.event_city
            FROM inquiries i
            JOIN inquiry_extractions e ON e.inquiry_id = i.inquiry_id
            WHERE i.external_id = 'inq-005'
            """
        )
        inquiry_id, event_city = cursor.fetchone()
        total_one_way_km = 0
        for origin in ORIGINS:
            km, _hours = get_route(f"{origin}, Finland", f"{event_city}, Finland")
            total_one_way_km += km
        total_distance_km = round(2 * total_one_way_km, 1)
        price = calculate_price(total_distance_km)
        cursor.execute(
            """
            INSERT INTO price_estimates (
                inquiry_id, total_distance_km, estimated_price_eur
            )
            VALUES (%s, %s, %s)
            """,
            (inquiry_id, total_distance_km, price),
        )

print(inquiry_id, total_distance_km, price)