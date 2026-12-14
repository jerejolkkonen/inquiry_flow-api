import requests
import streamlit as st

API = "http://127.0.0.1:8000"

st.title("Asiakkaat")

customers = requests.get(f"{API}/customers")
if customers.status_code != 200:
    st.error("API ei vastannut")
else:
    rows = customers.json()
    st.dataframe(rows)
    ids = [row["customer_id"] for row in rows]
    customer_id = st.selectbox("Näytä pyynnöt", ids)
    inquiries = requests.get(f"{API}/customers/{customer_id}/inquiries")
    if inquiries.status_code != 200:
        st.error("Pyyntöjä ei löytynyt")
    else:
        st.dataframe(inquiries.json())