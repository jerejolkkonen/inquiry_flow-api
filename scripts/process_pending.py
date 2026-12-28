import sys
import time
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ai_service import analyze_message
from maps_service import get_route
from pricing import calculate_price, ORIGINS

def split_name(customer_name):
    if customer_name is None:
        return None
    parts = customer_name.split()
    if len(parts) < 2:
        return None
    return parts[0], " ".join(parts[1:])

def process_one_pending():
    with psycopg.connect("dbname=inquiry_flow") as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT inquiry_id, external_id, raw_message, attempt_count
                FROM inquiries
                WHERE processing_status = 'pending'
                ORDER BY inquiry_id
                LIMIT 1
                FOR UPDATE SKIP LOCKED
                """
            )
            row = cursor.fetchone()
            if row is None:
                print("No pending inquiries")
                return False
            else:
                inquiry_id, external_id, raw_message, attempt_count = row
                attempt_count += 1
                try:
                    extracted = analyze_message(raw_message)
                    name = split_name(extracted.customer_name)
                    complete = (
                    extracted.is_gig_inquiry
                    and extracted.event_type is not None
                    and extracted.event_date is not None
                    and extracted.event_city is not None
                    and name is not None
                    )
                    status = "processed" if complete else "needs_review"
                    first_name = name[0] if name else None
                    last_name = name[1] if name else None
                    if name is not None:
                        cursor.execute(
                            """
                            INSERT INTO customers (first_name, last_name)
                            VALUES (%s, %s)
                            RETURNING customer_id
                            """,
                            (first_name, last_name),
                        )
                        customer_id = cursor.fetchone()[0]
                        cursor.execute(
                            """
                            UPDATE inquiries
                            SET customer_id = %s
                            WHERE inquiry_id = %s
                            """,
                            (customer_id, inquiry_id),
                        )
                    cursor.execute(
                        """
                        INSERT INTO inquiry_extractions (
                            inquiry_id, is_gig_inquiry, event_type, event_date,
                            event_city, guest_count, first_name, last_name
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            inquiry_id,
                            extracted.is_gig_inquiry,
                            extracted.event_type,
                            extracted.event_date,
                            extracted.event_city,
                            extracted.guest_count,
                            first_name,
                            last_name,
                        ),
                    )
                    cursor.execute(
                        """
                        UPDATE inquiries
                        SET processing_status = %s,
                            attempt_count = %s,
                            last_error = NULL
                        WHERE inquiry_id = %s
                        """,
                        (status, attempt_count, inquiry_id),
                    )
                    total_distance_km = None
                    price = None
                    if status == "processed":
                        total_one_way_km = 0
                        for origin in ORIGINS:
                            km, _hours = get_route(
                                f"{origin}, Finland",
                                f"{extracted.event_city}, Finland",
                            )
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
                    print(
                        inquiry_id,
                        external_id,
                        status,
                        extracted.event_type,
                        extracted.event_city,
                        extracted.event_date,
                        first_name,
                        last_name,
                        total_distance_km,
                        price,
                    )
                except Exception as error:
                    connection.rollback()
                    retry_status = (
                        "failed" if attempt_count >= 3 else "pending"
                    )
                    cursor.execute(
                        """
                        UPDATE inquiries
                        SET processing_status = %s,
                            attempt_count = %s,
                            last_error = %s
                        WHERE inquiry_id = %s
                        """,
                        (
                            retry_status,
                            attempt_count,
                            str(error),
                            inquiry_id,
                        ),
                    )
                    print(
                        inquiry_id,
                        external_id,
                        retry_status,
                        error,
                    )
                return True
                
def run_worker():
    waiting_for_work = False
    print("Waiting for pending inquiries. Stop with Ctrl+C.")
    try:
        while True:
            try:
                found = process_one_pending()
            except psycopg.Error as error:
                print("Database error:", error)
                waiting_for_work = False
                time.sleep(5)
                continue
            if found:
                waiting_for_work = False
                time.sleep(5)
            else:
                if not waiting_for_work:
                    print("No pending inquiries")
                    waiting_for_work = True
                time.sleep(5)
    except KeyboardInterrupt:
        print("Stopped")

if __name__ == "__main__":
    run_worker()