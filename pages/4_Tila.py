import requests
import streamlit as st

API = "http://127.0.0.1:8000"

st.title("Järjestelmän tila")

status = requests.get(f"{API}/status")
failed = requests.get(
    f"{API}/inquiries",
    params={"processing_status": "failed"},
)

if status.status_code != 200 or failed.status_code != 200:
    st.error("API ei vastannut")
else:
    st.subheader("Jono")
    st.dataframe(status.json()["processing_status"])
    st.subheader("Epäonnistuneet")
    st.dataframe(failed.json())

external_id = st.text_input("Palauta jonoon", placeholder="inq-007")
if st.button("Yritä uudelleen") and external_id:
    response = requests.post(f"{API}/inquiries/{external_id}/retry")
    if response.status_code == 200:
        st.success(response.json())
    else:
        st.error(response.json())