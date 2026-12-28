from datetime import date, datetime
from zoneinfo import ZoneInfo

import streamlit as st

from labels import MONTHS, PROCESSING_LABELS, QUOTE_LABELS, TABLE_HEADERS
from settings import REVIEW_TIMEOUT
from ui_helpers import api_request, show_api_error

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

INTEGER_COLUMNS = {
    "total_distance_km",
    "attempt_count",
    "inquiry_id",
    "customer_id",
}
PRICE_COLUMNS = {
    "estimated_price_eur",
    "offered_price_eur",
}


def format_table_value(column, value):
    if value is None or value == "":
        return ""
    if column in PRICE_COLUMNS:
        number = float(value)
        if number.is_integer():
            return str(int(number))
        return str(number)
    if column in INTEGER_COLUMNS:
        return str(int(round(value)))
    return value

STATUS_OPTIONS = [
    "Ei tarjousta",
    "Lähetetty",
    "Hyväksytty",
    "Hylätty",
]

EVENT_TYPES = ["Häät", "Syntymäpäivät", "Yritysjuhlat", "Valmistujaiset", "Muut"]
PROCESSING_FILTERS = {
    "Kaikki": None,
    **{label: code for code, label in PROCESSING_LABELS.items()},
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
            created = api_request(
                "POST",
                "/inquiries",
                json={
                    "received_at": received_at.isoformat(timespec="seconds"),
                    "raw_message": raw_message.strip(),
                },
            )
            if created is None:
                st.stop()
            if created.status_code == 201:
                st.session_state["created_id"] = created.json()["external_id"]
                st.rerun()
            else:
                show_api_error(created)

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
        processing_label = st.selectbox(
            "Käsittelyn tila",
            list(PROCESSING_FILTERS),
        )

    quote_filters = {
        "Kaikki": None,
        "Ei tarjousta": "none",
        "Lähetetty": "sent",
        "Hyväksytty": "accepted",
        "Hylätty": "rejected",
    }

    current_year = datetime.now(ZoneInfo("Europe/Helsinki")).year
    year_options = ["Kaikki", *range(current_year - 1, current_year + 3)]
    year_col, month_col, quote_col = st.columns(3)
    with year_col:
        event_year = st.selectbox("Vuosi", year_options)
    with month_col:
        event_month = st.selectbox("Kuukausi", list(MONTHS))
    with quote_col:
        quote_filter = st.selectbox("Tarjouksen tila", list(quote_filters))

    params = {"limit": 1000}
    if event_type != "Kaikki":
        params["event_type"] = event_type
    if event_city:
        params["event_city"] = event_city
    processing_status = PROCESSING_FILTERS[processing_label]
    if processing_status is not None:
        params["processing_status"] = processing_status
    if event_year != "Kaikki":
        params["event_year"] = event_year
    if MONTHS[event_month] is not None:
        params["event_month"] = MONTHS[event_month]
    if quote_filters[quote_filter] is not None:
        params["quote_status"] = quote_filters[quote_filter]

    response = api_request("GET", "/inquiries", params=params)
    if response is None:
        st.stop()
    if response.status_code != 200:
        show_api_error(response)
        st.stop()

    rows = []
    for row in response.json():
        display = {column: row[column] for column in TABLE_COLUMNS}
        display["processing_status"] = PROCESSING_LABELS.get(
            row["processing_status"],
            row["processing_status"],
        )
        display["quote_status"] = QUOTE_LABELS.get(
            row["quote_status"],
            "Ei tarjousta",
        )
        rows.append(display)
    rows.sort(key=lambda row: row["inquiry_id"], reverse=True)
    for row in rows:
        for column in TABLE_COLUMNS:
            row[column] = format_table_value(column, row[column])
    selected = st.dataframe(
        rows,
        column_config={
            column: TABLE_HEADERS[column]
            for column in TABLE_COLUMNS
        },
        on_select="rerun",
        selection_mode="single-row",
    )

    if selected.selection.rows:
        selected_id = rows[selected.selection.rows[0]]["external_id"]
        detail = api_request("GET", f"/inquiries/{selected_id}")
        if detail is None:
            st.stop()
        if detail.status_code != 200:
            st.error("Pyyntöä ei löytynyt")
            st.stop()
        row = detail.json()
        estimate = row["estimated_price_eur"]
        offered = row["offered_price_eur"]
        current_label = QUOTE_LABELS.get(row["quote_status"], "Ei tarjousta")
        price_key = f"price-{row['external_id']}-{offered}"

        st.subheader(row["external_id"])
        st.write("Alkuperäinen viesti")
        st.write(row["raw_message"])
        st.write(
            "Käsittelyn tila: "
            + PROCESSING_LABELS.get(row["processing_status"], row["processing_status"])
        )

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
                saved = api_request(
                    "PATCH",
                    f"/inquiries/{row['external_id']}/review",
                    timeout=REVIEW_TIMEOUT,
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
                if saved is None:
                    st.stop()
                if saved.status_code == 200:
                    st.rerun()
                else:
                    show_api_error(saved)

        elif row["processing_status"] == "failed":
            st.write("Käsittely epäonnistui.")
            if row["last_error"]:
                st.write(row["last_error"])
            if st.button("Palauta jonoon"):
                retried = api_request("POST", f"/inquiries/{row['external_id']}/retry")
                if retried is None:
                    st.stop()
                if retried.status_code == 200:
                    st.rerun()
                else:
                    show_api_error(retried)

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
                    saved = api_request(
                        "PATCH",
                        f"/inquiries/{row['external_id']}/quote",
                        json={
                            "quote_status": quote_status,
                            "offered_price_eur": offered_price,
                        },
                    )
                    if saved is None:
                        st.stop()
                    if saved.status_code == 200:
                        st.rerun()
                    else:
                        show_api_error(saved)

        st.divider()
        if st.button("Poista tarjouspyyntö"):
            deleted = api_request("DELETE", f"/inquiries/{row['external_id']}")
            if deleted is None:
                st.stop()
            if deleted.status_code == 200:
                st.rerun()
            else:
                show_api_error(deleted)


show_inquiries()
