import requests
import streamlit as st

API = "http://127.0.0.1:8000"

st.title("Analytiikka")

city = requests.get(f"{API}/analytics/gigs-by-city")
event_type = requests.get(f"{API}/analytics/gigs-by-event-type")
month = requests.get(f"{API}/analytics/inquiries-by-month")
rate = requests.get(f"{API}/analytics/acceptance-rate")

if any(
    response.status_code != 200
    for response in (city, event_type, month, rate)
):
    st.error("API ei vastannut")
else:
    st.subheader("Hinnoitellut keikat kaupungeittain")
    st.dataframe(city.json())
    st.subheader("Hinnoitellut keikat tapahtumatyypeittäin")
    st.dataframe(event_type.json())
    st.subheader("Pyynnöt kuukausittain")
    st.dataframe(month.json())
    st.subheader("Hyväksymisaste")
    summary = rate.json()
    st.dataframe(
        [
            {"tunnusluku": "Hyväksytty", "arvo": summary["accepted"]},
            {"tunnusluku": "Hylätty", "arvo": summary["rejected"]},
            {"tunnusluku": "Hyväksymisaste", "arvo": summary["acceptance_rate"]},
        ]
    )