from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from database import connect
from main import app

client = TestClient(app)


def delete_inquiry_rows(inquiry_id):
    with connect() as connection:
        row = connection.execute(
            "SELECT customer_id FROM inquiries WHERE inquiry_id = %s",
            (inquiry_id,),
        ).fetchone()
        if row is None:
            return
        customer_id = row[0]
        for table in ("quotes", "price_estimates", "inquiry_extractions", "inquiries"):
            connection.execute(
                f"DELETE FROM {table} WHERE inquiry_id = %s",
                (inquiry_id,),
            )
        if customer_id is not None:
            connection.execute(
                "DELETE FROM customers WHERE customer_id = %s",
                (customer_id,),
            )


@pytest.fixture
def review_inquiry_id():
    """Create one needs_review inquiry without a city and delete it after the test."""
    external_id = f"test-{uuid4()}"
    with connect() as connection:
        inquiry_id = connection.execute(
            """
            INSERT INTO inquiries (
                external_id, raw_message, received_at, processing_status
            )
            VALUES (%s, 'Test message', now(), 'needs_review')
            RETURNING inquiry_id
            """,
            (external_id,),
        ).fetchone()[0]
        connection.execute(
            """
            INSERT INTO inquiry_extractions (
                inquiry_id, is_gig_inquiry, event_type, event_date
            )
            VALUES (%s, true, 'Häät', '2031-03-09')
            """,
            (inquiry_id,),
        )

    yield external_id
    delete_inquiry_rows(inquiry_id)


@pytest.fixture
def processed_inquiry_id():
    """Create one processed inquiry and delete it after the test."""
    external_id = f"test-{uuid4()}"
    with connect() as connection:
        inquiry_id = connection.execute(
            """
            INSERT INTO inquiries (
                external_id, raw_message, received_at, processing_status
            )
            VALUES (%s, 'Test message', now(), 'processed')
            RETURNING inquiry_id
            """,
            (external_id,),
        ).fetchone()[0]
        connection.execute(
            """
            INSERT INTO inquiry_extractions (
                inquiry_id, is_gig_inquiry, event_type, event_date, event_city
            )
            VALUES (%s, true, 'Häät', '2031-03-09', 'Tampere')
            """,
            (inquiry_id,),
        )
        connection.execute(
            """
            INSERT INTO price_estimates (
                inquiry_id, total_distance_km, estimated_price_eur
            )
            VALUES (%s, 400, 1580)
            """,
            (inquiry_id,),
        )

    yield external_id
    delete_inquiry_rows(inquiry_id)


def test_status_returns_processing_counts():
    response = client.get("/status")
    assert response.status_code == 200
    body = response.json()
    assert "processing_status" in body
    assert isinstance(body["processing_status"], list)
    assert "quote_status" in body
    assert isinstance(body["quote_status"], list)


def test_get_inquiry_finds_the_created_inquiry(processed_inquiry_id):
    response = client.get(f"/inquiries/{processed_inquiry_id}")
    assert response.status_code == 200
    body = response.json()
    assert body["external_id"] == processed_inquiry_id
    assert body["raw_message"]


def test_retry_rejects_a_processed_inquiry(processed_inquiry_id):
    response = client.post(f"/inquiries/{processed_inquiry_id}/retry")
    assert response.status_code == 409


def test_review_rejects_a_processed_inquiry(processed_inquiry_id):
    response = client.patch(
        f"/inquiries/{processed_inquiry_id}/review",
        json={"is_gig_inquiry": True},
    )
    assert response.status_code == 409


def test_retry_rejects_an_inquiry_waiting_for_review(review_inquiry_id):
    response = client.post(f"/inquiries/{review_inquiry_id}/retry")
    assert response.status_code == 409


def test_quote_rejects_an_inquiry_waiting_for_review(review_inquiry_id):
    response = client.patch(
        f"/inquiries/{review_inquiry_id}/quote",
        json={"quote_status": "sent", "offered_price_eur": 1600},
    )
    assert response.status_code == 409


@pytest.mark.parametrize(
    "filters, found",
    [
        ({"event_year": 2031}, True),
        ({"event_year": 2031, "event_month": 3}, True),
        ({"event_year": 2031, "event_month": 3, "event_day": 9}, True),
        ({"event_month": 3, "event_day": 9}, True),
        ({"event_year": 2030}, False),
        ({"event_year": 2031, "event_month": 4}, False),
        ({"event_year": 2031, "event_month": 3, "event_day": 10}, False),
    ],
)
def test_date_filters(review_inquiry_id, filters, found):
    response = client.get("/inquiries", params={**filters, "limit": 1000})
    assert response.status_code == 200
    ids = [row["external_id"] for row in response.json()]
    assert (review_inquiry_id in ids) == found


def test_complete_review_is_priced(review_inquiry_id, monkeypatch):
    # Replace Google Routes: each origin is 100 km away, so the round trips total 400 km.
    monkeypatch.setattr(
        "pricing.get_route",
        lambda origin, destination: (100, 1.5),
    )
    response = client.patch(
        f"/inquiries/{review_inquiry_id}/review",
        json={
            "is_gig_inquiry": True,
            "event_type": "Häät",
            "event_date": "2031-03-09",
            "event_city": "Tampere",
            "first_name": "Testi",
            "last_name": "Asiakas",
        },
    )
    assert response.status_code == 200
    assert response.json()["processing_status"] == "processed"

    saved = client.get(f"/inquiries/{review_inquiry_id}").json()
    assert saved["processing_status"] == "processed"
    assert saved["event_city"] == "Tampere"
    assert saved["total_distance_km"] == 400
    assert float(saved["estimated_price_eur"]) == 1580


def test_quote_status_filter(processed_inquiry_id):
    missing = client.get(
        "/inquiries",
        params={"quote_status": "none", "limit": 1000},
    )
    assert missing.status_code == 200
    assert processed_inquiry_id in [row["external_id"] for row in missing.json()]

    saved = client.patch(
        f"/inquiries/{processed_inquiry_id}/quote",
        json={"quote_status": "sent", "offered_price_eur": 1600},
    )
    assert saved.status_code == 200

    sent = client.get(
        "/inquiries",
        params={"quote_status": "sent", "limit": 1000},
    )
    assert processed_inquiry_id in [row["external_id"] for row in sent.json()]

    missing_again = client.get(
        "/inquiries",
        params={"quote_status": "none", "limit": 1000},
    )
    assert processed_inquiry_id not in [row["external_id"] for row in missing_again.json()]


def test_api_assigns_consecutive_external_ids():
    created = []
    try:
        for _ in range(2):
            response = client.post(
                "/inquiries",
                json={
                    "received_at": "2031-03-01T12:00:00+02:00",
                    "raw_message": "Test message",
                },
            )
            assert response.status_code == 201
            created.append(response.json()["external_id"])
        first, second = [int(value.removeprefix("inq-")) for value in created]
        assert first > 100
        assert second == first + 1
    finally:
        with connect() as connection:
            connection.execute(
                "DELETE FROM inquiries WHERE external_id = ANY(%s)",
                (created,),
            )


def test_delete_removes_the_inquiry_and_its_rows(processed_inquiry_id):
    client.patch(
        f"/inquiries/{processed_inquiry_id}/quote",
        json={"quote_status": "sent", "offered_price_eur": 1600},
    )
    response = client.delete(f"/inquiries/{processed_inquiry_id}")
    assert response.status_code == 200
    assert client.get(f"/inquiries/{processed_inquiry_id}").status_code == 404

    with connect() as connection:
        leftover = connection.execute(
            """
            SELECT
                (SELECT count(*) FROM inquiry_extractions e
                 JOIN inquiries i USING (inquiry_id)
                 WHERE i.external_id = %s),
                (SELECT count(*) FROM quotes q
                 JOIN inquiries i USING (inquiry_id)
                 WHERE i.external_id = %s)
            """,
            (processed_inquiry_id, processed_inquiry_id),
        ).fetchone()
    assert leftover == (0, 0)


def test_delete_missing_inquiry_returns_404():
    response = client.delete("/inquiries/does-not-exist")
    assert response.status_code == 404


def test_create_inquiry_stores_a_pending_message():
    external_id = f"test-{uuid4()}"
    response = client.post(
        "/inquiries",
        json={
            "external_id": external_id,
            "received_at": "2031-03-01T12:00:00+02:00",
            "raw_message": "Hei, tarvitsisimme bändin häihin.",
        },
    )
    assert response.status_code == 201
    assert response.json()["processing_status"] == "pending"

    saved = client.get(f"/inquiries/{external_id}").json()
    assert saved["raw_message"] == "Hei, tarvitsisimme bändin häihin."
    assert saved["processing_status"] == "pending"

    with connect() as connection:
        connection.execute(
            "DELETE FROM inquiries WHERE external_id = %s",
            (external_id,),
        )


def test_create_inquiry_rejects_an_empty_message():
    response = client.post(
        "/inquiries",
        json={
            "received_at": "2031-03-01T12:00:00+02:00",
            "raw_message": "   ",
        },
    )
    assert response.status_code == 422
