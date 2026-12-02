import os

import requests
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GOOGLE_MAPS_API_KEY")

def get_route(origin, destination):
    url = "https://routes.googleapis.com/directions/v2:computeRoutes"

    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": "routes.duration,routes.distanceMeters",
    }

    body = {
        "origin": {"address": origin},
        "destination": {"address": destination},
        "travelMode": "DRIVE",
    }

    response = requests.post(url, headers=headers, json=body)
    data = response.json()
    route = data["routes"][0]

    distance_km = round(route.get("distanceMeters", 0) / 1000, 1)
    duration_hours = round(int(route["duration"].replace("s", "")) / 3600, 2)

    return distance_km, duration_hours