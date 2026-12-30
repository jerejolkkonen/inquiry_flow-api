import altair as alt
import streamlit as st

from labels import ANALYTICS_HEADERS, MONTH_NAMES, PROCESSING_LABELS, QUOTE_LABELS
from ui_helpers import api_request, show_api_error


def finnish_table(rows):
    return [
        {ANALYTICS_HEADERS.get(column, column): value for column, value in row.items()}
        for row in rows
    ]


def month_axis_label(value, include_year):
    year, month_number = value.split("-")
    name = MONTH_NAMES[month_number]
    if include_year:
        return f"{name} {year}"
    return name


st.title("Analytiikka")

status = api_request("GET", "/status")
city = api_request("GET", "/analytics/gigs-by-city")
event_type = api_request("GET", "/analytics/gigs-by-event-type")
month = api_request("GET", "/analytics/inquiries-by-month")

if any(response is None for response in (status, city, event_type, month)):
    st.stop()

if any(
    response.status_code != 200
    for response in (status, city, event_type, month)
):
    show_api_error(status if status.status_code != 200 else city)
    st.stop()

status_left, status_right = st.columns(2)
with status_left:
    st.subheader("Tarjouspyyntöjen tilat")
    st.dataframe(
        [
            {
                "Tila": PROCESSING_LABELS.get(row["status"], row["status"]),
                "Määrä": row["count"],
            }
            for row in status.json()["processing_status"]
        ],
        height="content",
    )
with status_right:
    st.subheader("Tarjouksien tilat")
    st.dataframe(
        [
            {
                "Tila": QUOTE_LABELS.get(row["status"], row["status"]),
                "Määrä": row["count"],
            }
            for row in status.json()["quote_status"]
        ],
        height="content",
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
    st.dataframe(finnish_table(city_rows))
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
    st.dataframe(finnish_table(event_rows))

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
            finnish_table(month_only),
            height="content",
        )
        st.table(
            finnish_table(
                [
                    {**row, "month": "Yhteensä"}
                    for row in month_rows
                    if row["month"] == "Total"
                ]
            ),
            hide_index=True,
            hide_header=True,
        )
