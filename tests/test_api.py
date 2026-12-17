from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

def test_status_returns_processing_counts():
    response = client.get("/status")
    assert response.status_code == 200
    body = response.json()
    assert "processing_status" in body
    assert isinstance(body["processing_status"], list)

def test_get_inquiry_finds_inq_007():
    response = client.get("/inquiries/inq-007")
    assert response.status_code == 200
    assert response.json()["external_id"] == "inq-007"

def test_retry_rejects_a_processed_inquiry():
    response = client.post("/inquiries/inq-007/retry")
    assert response.status_code == 404