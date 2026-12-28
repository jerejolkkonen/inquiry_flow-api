import requests
import streamlit as st

from settings import API_URL, REQUEST_TIMEOUT


def api_request(method, path, timeout=REQUEST_TIMEOUT, **kwargs):
    try:
        return requests.request(
            method,
            f"{API_URL}{path}",
            timeout=timeout,
            **kwargs,
        )
    except requests.exceptions.RequestException:
        st.error("API ei ole käynnissä. Käynnistä se ja päivitä sivu.")
        return None


def show_api_error(response, fallback="API ei vastannut"):
    try:
        payload = response.json()
        detail = payload.get("detail", payload)
    except ValueError:
        detail = fallback
    st.error(detail)
