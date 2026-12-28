import altair as alt
import requests
import streamlit as st

API = "http://127.0.0.1:8000"
QUOTE_LABELS = {
    "none": "Ei tarjousta",
    "sent": "Lähetetty",
    "accepted": "Hyväksytty",
    "rejected": "Hylätty",
}
MONTH_NAMES = {
    "01": "Tammikuu",
    "02": "Helmikuu",
    "03": "Maaliskuu",
    "04": "Huhtikuu",
    "05": "Toukokuu",
    "06": "Kesäkuu",
    "07": "Heinäkuu",
    "08": "Elokuu",
    "09": "Syyskuu",
    "10": "Lokakuu",
    "11": "Marraskuu",
    "12": "Joulukuu",
}


def month_axis_label(value, include_year):
    year, month = value.split("-")
    name = MONTH_NAMES[month]
    if include_year:
        return f"{name} {year}"
    return name

st.title("Analytiikka")

try:
    status = requests.get(f"{API}/status")
    city = requests.get(f"{API}/analytics/gigs-by-city")
    event_type = requests.get(f"{API}/analytics/gigs-by-event-type")
    month = requests.get(f"{API}/analytics/inquiries-by-month")
except requests.exceptions.ConnectionError:
    st.error("API ei ole käynnissä. Käynnistä se ja päivitä sivu.")
    st.stop()

if any(
    response.status_code != 200
    for response in (status, city, event_type, month)
):
    st.error("API ei vastannut")
else:
    st.subheader("Tarjouspyyntöjen tilat")
    st.dataframe(status.json()["processing_status"])
    st.subheader("Tarjouksien tilat")
    st.dataframe(
        [
            {
                "status": QUOTE_LABELS.get(row["status"], row["status"]),
                "count": row["count"],
            }
            for row in status.json()["quote_status"]
        ]
    )
    st.subheader("Hinnoitellut tarjouspyynnöt kaupungeittain")
    city_rows = city.json()
    st.bar_chart(
        city_rows,
        x="event_city",
        y="gigs",
        x_label="",
        y_label="",
        horizontal=True,
        sort="-gigs",
    )
    with st.expander("Näytä taulukko"):
        st.dataframe(city_rows)
    st.subheader("Hinnoitellut tarjouspyynnöt tapahtumatyypeittäin")
    event_rows = event_type.json()
    st.bar_chart(
        event_rows,
        x="event_type",
        y="gigs",
        x_label="",
        y_label="",
        horizontal=True,
        sort="-gigs",
    )
    with st.expander("Näytä taulukko"):
        st.dataframe(event_rows)
    st.subheader("Tarjouspyynnöt kuukausittain")
    month_rows = month.json()
    month_only = [row for row in month_rows if row["month"] != "Total"]
    years = {row["month"][:4] for row in month_only}
    include_year = len(years) > 1
    chart_rows = [
        {
            "month": month_axis_label(row["month"], include_year),
            "inquiries": row["inquiries"],
        }
        for row in month_only
    ]
    longest_label = max((len(row["month"]) for row in chart_rows), default=0)
    label_angle = 0 if len(chart_rows) <= 6 and longest_label <= 8 else -45
    month_chart = (
        alt.Chart(alt.Data(values=chart_rows))
        .mark_bar()
        .encode(
            x=alt.X(
                "month:N",
                sort=None,
                axis=alt.Axis(
                    title=None,
                    labelAngle=label_angle,
                    labelOverlap=False,
                ),
            ),
            y=alt.Y(
                "inquiries:Q",
                axis=alt.Axis(title=None),
            ),
        )
    )
    st.altair_chart(month_chart, width="stretch")
    with st.expander("Näytä taulukko"):
        with st.container(gap=None):
            st.dataframe(
                month_only,
                height="content",
            )
            st.table(
                [row for row in month_rows if row["month"] == "Total"],
                hide_index=True,
                hide_header=True,
            )