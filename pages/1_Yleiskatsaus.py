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
    st.json(prices.json())