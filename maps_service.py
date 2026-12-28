import os

import requests
from dotenv import load_dotenv

from settings import REQUEST_TIMEOUT

load_dotenv()


class RouteError(Exception):
    pass


def get_api_key():
    api_key = os.getenv("GOOGLE_MAPS_API_KEY")
    if not api_key:
        raise RouteError("GOOGLE_MAPS_API_KEY is missing")
    return api_key


def get_route(origin, destination):
    url = "https://routes.googleapis.com/directions/v2:computeRoutes"
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": get_api_key(),
        "X-Goog-FieldMask": "routes.duration,routes.distanceMeters",
    }
    body = {
        "origin": {"address": origin},
        "destination": {"address": destination},
        "travelMode": "DRIVE",
    }

    try:
        response = requests.post(
            url,
            headers=headers,
            json=body,
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError) as error:
        raise RouteError("driving distance could not be calculated") from error

    routes = data.get("routes") or []
    if not routes:
        raise RouteError("driving distance could not be calculated")

    route = routes[0]
    if "distanceMeters" not in route or "duration" not in route:
        raise RouteError("driving distance could not be calculated")

    distance_km = round(route["distanceMeters"] / 1000)
    duration_hours = round(int(str(route["duration"]).replace("s", "")) / 3600, 2)
    return distance_km, duration_hours
