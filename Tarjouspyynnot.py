from datetime import date, datetime
from zoneinfo import ZoneInfo

import requests
import streamlit as st

st.set_page_config(page_title="Tarjouspyynnöt")
st.markdown(
    """
    <style>
    div[data-testid="stTextInput"]:focus-within input::placeholder {
        color: transparent;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

API = "http://127.0.0.1:8000"

TABLE_COLUMNS = [
    "first_name",
    "last_name",
    "event_type",
    "event_city",
    "event_date",
    "guest_count",
    "processing_status",
    "quote_status",
    "estimated_price_eur",
    "offered_price_eur",
    "total_distance_km",
    "attempt_count",
    "inquiry_id",
    "external_id",
    "customer_id",
]

QUOTE_STATUSES = {
    "Lähetetty": "sent",
    "Hyväksytty": "accepted",
    "Hylätty": "rejected",
}

CODE_BY_LABEL = {label: code for label, code in QUOTE_STATUSES.items()}
CODE_BY_LABEL["Ei tarjousta"] = None

LABEL_BY_STATUS = {code: label for label, code in CODE_BY_LABEL.items()}
LABEL_BY_STATUS["not_created"] = "Ei luotu"
LABEL_BY_STATUS["draft"] = "Luonnos"
LABEL_BY_STATUS["expired"] = "Vanhentunut"

STATUS_OPTIONS = [
    "Ei tarjousta",
    "Lähetetty",
    "Hyväksytty",
    "Hylätty",
]

EVENT_TYPES = ["Häät", "Syntymäpäivät", "Yritysjuhlat", "Valmistujaiset", "Muut"]
MONTHS = {
    "Kaikki": None,
    "Tammikuu": 1,
    "Helmikuu": 2,
    "Maaliskuu": 3,
    "Huhtikuu": 4,
    "Toukokuu": 5,
    "Kesäkuu": 6,
    "Heinäkuu": 7,
    "Elokuu": 8,
    "Syyskuu": 9,
    "Lokakuu": 10,
    "Marraskuu": 11,
    "Joulukuu": 12,
}

st.title("Tarjouspyynnöt")

if st.session_state.get("created_id"):
    st.success(
        f"Pyyntö {st.session_state.pop('created_id')} tallennettiin. "
        "Se odottaa käsittelyä."
    )

with st.expander("Lisää tarjouspyyntö"):
    raw_message = st.text_area("Viesti")
    if st.button("Tallenna pyyntö"):
        if not raw_message.strip():
            st.error("Kirjoita viesti.")
        else:
            received_at = datetime.now(ZoneInfo("Europe/Helsinki")).replace(microsecond=0)
            try:
                created = requests.post(
                    f"{API}/inquiries",
                    json={
                        "received_at": received_at.isoformat(timespec="seconds"),
                        "raw_message": raw_message.strip(),
                    },
                )
            except requests.exceptions.ConnectionError:
                st.error("API ei ole käynnissä. Käynnistä se ja päivitä sivu.")
            else:
                if created.status_code == 200:
                    st.session_state["created_id"] = created.json()["external_id"]
                    st.rerun()
                else:
                    st.error(created.json())

@st.fragment(run_every=5)
def show_inquiries():
    left, middle, right = st.columns(3)
    with left:
        event_type = st.selectbox(
            "Tapahtumatyyppi",
            ["Kaikki", "Häät", "Syntymäpäivät", "Yritysjuhlat", "Valmistujaiset", "Muut"],
        )
    with middle:
        event_city = st.text_input("Kaupunki", placeholder="Kaikki")
    with right:
        processing_status = st.selectbox(
            "Käsittelyn tila",
            ["Kaikki", "pending", "processed", "needs_review", "failed"],
        )

    QUOTE_FILTERS = {
        "Kaikki": None,
        "Ei tarjousta": "none",
        "Lähetetty": "sent",
        "Hyväksytty": "accepted",
        "Hylätty": "rejected",
    }

    year_col, month_col, quote_col = st.columns(3)
    with year_col:
        event_year = st.selectbox("Vuosi", ["Kaikki", 2026, 2027, 2028])
    with month_col:
        event_month = st.selectbox("Kuukausi", list(MONTHS))
    with quote_col:
        quote_filter = st.selectbox("Tarjouksen tila", list(QUOTE_FILTERS))

    params = {}
    if event_type != "Kaikki":
        params["event_type"] = event_type
    if event_city:
        params["event_city"] = event_city
    if processing_status != "Kaikki":
        params["processing_status"] = processing_status
    if event_year != "Kaikki":
        params["event_year"] = event_year
    if MONTHS[event_month] is not None:
        params["event_month"] = MONTHS[event_month]
    if QUOTE_FILTERS[quote_filter] is not None:
        params["quote_status"] = QUOTE_FILTERS[quote_filter]

    params["limit"] = 1000

    try:
        response = requests.get(f"{API}/inquiries", params=params)
    except requests.exceptions.ConnectionError:
        st.error("API ei ole käynnissä. Käynnistä se ja päivitä sivu.")
        st.stop()

    if response.status_code != 200:
        st.error(f"API palautti {response.status_code}")
    else:
        rows = [
            {column: row[column] for column in TABLE_COLUMNS}
            for row in response.json()
        ]
        for row in rows:
            row["quote_status"] = LABEL_BY_STATUS.get(
                row["quote_status"],
                "Ei tarjousta",
            )
        rows.sort(key=lambda row: row["inquiry_id"], reverse=True)
        selected = st.dataframe(
            rows,
            on_select="rerun",
            selection_mode="single-row",
        )

        if selected.selection.rows:
            selected_id = rows[selected.selection.rows[0]]["external_id"]
            try:
                detail = requests.get(f"{API}/inquiries/{selected_id}")
            except requests.exceptions.ConnectionError:
                st.error("API ei ole käynnissä. Käynnistä se ja päivitä sivu.")
                st.stop()
            if detail.status_code != 200:
                st.error("Pyyntöä ei löytynyt")
                st.stop()
            row = detail.json()
            estimate = row["estimated_price_eur"]
            offered = row["offered_price_eur"]
            current_label = LABEL_BY_STATUS.get(row["quote_status"], "Ei tarjousta")
            price_key = f"price-{row['external_id']}-{offered}"

            st.subheader(row["external_id"])
            st.write("Alkuperäinen viesti")
            st.write(row["raw_message"])
            st.write(f"Käsittelyn tila: {row['processing_status']}")

            if row["processing_status"] == "needs_review":
                st.write("Täydennä puuttuvat tiedot.")
                is_gig = st.checkbox(
                    "Keikkakysely",
                    value=bool(row["is_gig_inquiry"]),
                    key=f"gig-{row['external_id']}",
                )
                type_options = ["Ei tiedossa"] + EVENT_TYPES
                current_type = row["event_type"] if row["event_type"] in EVENT_TYPES else "Ei tiedossa"
                event_type_value = st.selectbox(
                    "Tapahtumatyyppi",
                    type_options,
                    index=type_options.index(current_type),
                    key=f"type-{row['external_id']}",
                )
                event_date_value = st.date_input(
                    "Päivämäärä",
                    value=date.fromisoformat(row["event_date"]) if row["event_date"] else None,
                    key=f"date-{row['external_id']}",
                )
                city_value = st.text_input(
                    "Kaupunki",
                    value=row["event_city"] or "",
                    key=f"city-{row['external_id']}",
                )
                guest_value = st.text_input(
                    "Vierasmäärä",
                    value=row["guest_count"] or "",
                    key=f"guests-{row['external_id']}",
                )
                name_col, surname_col = st.columns(2)
                with name_col:
                    first_name_value = st.text_input(
                        "Etunimi",
                        value=row["first_name"] or "",
                        key=f"first-{row['external_id']}",
                    )
                with surname_col:
                    last_name_value = st.text_input(
                        "Sukunimi",
                        value=row["last_name"] or "",
                        key=f"last-{row['external_id']}",
                    )
                if st.button("Tallenna korjaus"):
                    saved = requests.patch(
                        f"{API}/inquiries/{row['external_id']}/review",
                        json={
                            "is_gig_inquiry": is_gig,
                            "event_type": None if event_type_value == "Ei tiedossa" else event_type_value,
                            "event_date": None if event_date_value is None else event_date_value.isoformat(),
                            "event_city": city_value,
                            "guest_count": guest_value,
                            "first_name": first_name_value,
                            "last_name": last_name_value,
                        },
                    )
                    if saved.status_code == 200:
                        st.rerun()
                    else:
                        st.error(saved.json())

            elif row["processing_status"] == "failed":
                st.write("Käsittely epäonnistui.")
                if row["last_error"]:
                    st.write(row["last_error"])
                if st.button("Palauta jonoon"):
                    retried = requests.post(f"{API}/inquiries/{row['external_id']}/retry")
                    if retried.status_code == 200:
                        st.rerun()
                    else:
                        st.error(retried.json())

            elif row["processing_status"] == "processed":
                st.write(f"Hinta-arvio: {estimate}")
                use_estimate = st.button(
                    "Käytä arviota",
                    disabled=estimate is None,
                )

                if use_estimate:
                    st.session_state[price_key] = float(estimate)
                    st.rerun()
                price_col, status_col = st.columns(2)
                with price_col:
                    offered_price = st.number_input(
                        "Tarjottu hinta (€)",
                        min_value=0.0,
                        step=20.0,
                        value=None if offered is None else float(offered),
                        key=price_key,
                    )
                with status_col:
                    status_options = STATUS_OPTIONS
                    if current_label not in status_options:
                        status_options = [current_label, *STATUS_OPTIONS]
                    quote_label = st.selectbox(
                        "Tarjouksen tila",
                        status_options,
                        index=status_options.index(current_label),
                        key=f"status-{row['external_id']}-{row['quote_status']}",
                    )

                if st.button("Tallenna tarjous"):
                    quote_status = CODE_BY_LABEL.get(quote_label)
                    if quote_status is None or offered_price is None:
                        st.error("Valitse tila ja kirjoita hinta. Tyhjää tarjousta ei voi tallentaa.")
                    else:
                        saved = requests.patch(
                            f"{API}/inquiries/{row['external_id']}/quote",
                            json={
                                "quote_status": quote_status,
                                "offered_price_eur": offered_price,
                            },
                        )
                        if saved.status_code == 200:
                            st.rerun()
                        else:
                            st.error(saved.json())

            st.divider()
            if st.button("Poista tarjouspyyntö"):
                try:
                    deleted = requests.delete(f"{API}/inquiries/{row['external_id']}")
                except requests.exceptions.ConnectionError:
                    st.error("API ei ole käynnissä. Käynnistä se ja päivitä sivu.")
                else:
                    if deleted.status_code == 200:
                        st.rerun()
                    else:
                        st.error(deleted.json())


show_inquiries()