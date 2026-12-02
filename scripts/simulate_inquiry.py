import requests

response = requests.post(
    "http://127.0.0.1:8000/inquiries",
    json={
        "external_id": "inq-sim-001",
        "received_at": "2026-12-02T09:00:00+02:00",
        "raw_message": (
            "Moi! Täällä Matti Meikäläinen. Tarvitsemme bilebändin "
            "Helsingissä 15.6.2027. Juhla on häät, ja väkeä tulee noin 80."
        ),
    },
)
print(response.status_code)
print(response.json())