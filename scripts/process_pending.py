import logging
import sys
import time
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from pydantic import ValidationError

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ai_service import analyze_message
from database import connect
from maps_service import RouteError
from pricing import estimate_for_city

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger(__name__)


def split_name(customer_name):
    if customer_name is None:
        return None
    parts = customer_name.split()
    if len(parts) < 2:
        return None
    return parts[0], " ".join(parts[1:])


def recover_interrupted_inquiries():
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE inquiries
                SET processing_status = 'pending'
                WHERE processing_status = 'processing'
                """
            )
            recovered = cursor.rowcount
    if recovered:
        logger.info("Returned %s interrupted inquiries to pending", recovered)


def claim_one_pending():
    with connect() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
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
                return None
            attempt_count = row["attempt_count"] + 1
            cursor.execute(
                """
                UPDATE inquiries
                SET processing_status = 'processing',
                    attempt_count = %s
                WHERE inquiry_id = %s
                """,
                (attempt_count, row["inquiry_id"]),
            )
            row["attempt_count"] = attempt_count
            return row


def save_success(inquiry_id, extracted, name, status, distance_km, price):
    first_name = name[0] if name else None
    last_name = name[1] if name else None
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "DELETE FROM inquiry_extractions WHERE inquiry_id = %s",
                (inquiry_id,),
            )
            cursor.execute(
                "DELETE FROM price_estimates WHERE inquiry_id = %s",
                (inquiry_id,),
            )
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
            if status == "processed":
                cursor.execute(
                    """
                    INSERT INTO price_estimates (
                        inquiry_id, total_distance_km, estimated_price_eur
                    )
                    VALUES (%s, %s, %s)
                    """,
                    (inquiry_id, distance_km, price),
                )
            cursor.execute(
                """
                UPDATE inquiries
                SET processing_status = %s,
                    last_error = NULL
                WHERE inquiry_id = %s
                """,
                (status, inquiry_id),
            )


def save_failure(inquiry_id, attempt_count, error):
    retry_status = "failed" if attempt_count >= 3 else "pending"
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE inquiries
                SET processing_status = %s,
                    last_error = %s
                WHERE inquiry_id = %s
                """,
                (retry_status, str(error), inquiry_id),
            )
    return retry_status


def process_one_pending():
    row = claim_one_pending()
    if row is None:
        return False

    inquiry_id = row["inquiry_id"]
    external_id = row["external_id"]
    attempt_count = row["attempt_count"]
    try:
        extracted = analyze_message(row["raw_message"])
        name = split_name(extracted.customer_name)
        complete = (
            extracted.is_gig_inquiry
            and extracted.event_type is not None
            and extracted.event_date is not None
            and extracted.event_city is not None
            and name is not None
        )
        status = "processed" if complete else "needs_review"
        distance_km = None
        price = None
        if status == "processed":
            distance_km, price = estimate_for_city(extracted.event_city)
        save_success(inquiry_id, extracted, name, status, distance_km, price)
        logger.info(
            "%s %s %s %s %s %s",
            inquiry_id,
            external_id,
            status,
            extracted.event_type,
            extracted.event_city,
            price,
        )
    except (RouteError, ValidationError, ValueError, OSError) as error:
        retry_status = save_failure(inquiry_id, attempt_count, error)
        logger.warning("%s %s %s %s", inquiry_id, external_id, retry_status, error)
    except Exception as error:
        retry_status = save_failure(inquiry_id, attempt_count, error)
        logger.exception("%s %s %s", inquiry_id, external_id, retry_status)
    return True


def run_worker():
    waiting_for_work = False
    logger.info("Waiting for pending inquiries. Stop with Ctrl+C.")
    recover_interrupted_inquiries()
    try:
        while True:
            try:
                found = process_one_pending()
            except psycopg.Error as error:
                logger.error("Database error: %s", error)
                waiting_for_work = False
                time.sleep(5)
                continue
            if found:
                waiting_for_work = False
                time.sleep(5)
            else:
                if not waiting_for_work:
                    logger.info("No pending inquiries")
                    waiting_for_work = True
                time.sleep(5)
    except KeyboardInterrupt:
        logger.info("Stopped")


if __name__ == "__main__":
    run_worker()
