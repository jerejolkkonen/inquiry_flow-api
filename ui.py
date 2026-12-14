import requests
import streamlit as st

API = "http://127.0.0.1:8000"

st.title("Tarjouspyynnöt")

event_type = st.selectbox(
    "Tapahtumatyyppi",
    ["", "Häät", "Syntymäpäivät", "Yritysjuhlat", "Valmistujaiset", "Muut"],
)
event_city = st.text_input("Kaupunki")
processing_status = st.selectbox(
    "Käsittelyn tila",
    ["", "pending", "processing", "processed", "needs_review", "failed"],
)

params = {}
if event_type:
    params["event_type"] = event_type
if event_city:
    params["event_city"] = event_city
if processing_status:
    params["processing_status"] = processing_status

response = requests.get(f"{API}/inquiries", params=params)
if response.status_code != 200:
    st.error(f"API palautti {response.status_code}")
else:
    st.dataframe(response.json())