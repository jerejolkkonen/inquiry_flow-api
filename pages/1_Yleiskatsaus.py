import requests
import streamlit as st

API = "http://127.0.0.1:8000"

st.title("Yleiskatsaus")

status = requests.get(f"{API}/status")
prices = requests.get(f"{API}/analytics/price-summary")

if status.status_code != 200 or prices.status_code != 200:
    st.error("API ei vastannut")
else:
    st.subheader("Käsittelyn tilat")
    st.dataframe(status.json()["processing_status"])
    st.subheader("Hinnoitellut keikat")
    summary = prices.json()
    st.dataframe(
        [
            {"tunnusluku": "Keikkoja", "arvo": summary["priced_gigs"]},
            {"tunnusluku": "Keskihinta (€)", "arvo": summary["average_price_eur"]},
            {"tunnusluku": "Yhteensä (€)", "arvo": summary["total_price_eur"]},
        ]
    )