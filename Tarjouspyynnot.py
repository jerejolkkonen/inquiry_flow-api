import requests
import streamlit as st

st.set_page_config(page_title="Tarjouspyynnöt")

API = "http://127.0.0.1:8000"

QUOTE_STATUSES = {
    "Luonnos": "draft",
    "Lähetetty": "sent",
    "Hyväksytty": "accepted",
    "Hylätty": "rejected",
    "Vanhentunut": "expired",
}

CODE_BY_LABEL = {label: code for label, code in QUOTE_STATUSES.items()}
CODE_BY_LABEL["Ei luotu"] = "not_created"
CODE_BY_LABEL["Ei tarjousta"] = None

LABEL_BY_STATUS = {code: label for label, code in CODE_BY_LABEL.items()}

STATUS_OPTIONS = [
    "Ei tarjousta",
    "Ei luotu",
    "Luonnos",
    "Lähetetty",
    "Hyväksytty",
    "Hylätty",
    "Vanhentunut",
]

st.title("Tarjouspyynnöt")

left, middle, right = st.columns(3)
with left:
    event_type = st.selectbox(
        "Tapahtumatyyppi",
        ["Kaikki", "Häät", "Syntymäpäivät", "Yritysjuhlat", "Valmistujaiset", "Muut"],
    )
with middle:
    event_city = st.text_input("Kaupunki")
with right:
    processing_status = st.selectbox(
        "Käsittelyn tila",
        ["Kaikki", "pending", "processing", "processed", "needs_review", "failed"],
    )

params = {}
if event_type != "Kaikki":
    params["event_type"] = event_type
if event_city:
    params["event_city"] = event_city
if processing_status != "Kaikki":
    params["processing_status"] = processing_status

response = requests.get(f"{API}/inquiries", params=params)
if response.status_code != 200:
    st.error(f"API palautti {response.status_code}")
else:
    rows = response.json()
    selected = st.dataframe(
        rows,
        on_select="rerun",
        selection_mode="single-row",
    )

    if not selected.selection.rows:
        st.caption("Valitse taulukosta rivi, jolle kirjataan tarjous.")
    else:
        row = rows[selected.selection.rows[0]]
        estimate = row["estimated_price_eur"]
        offered = row["offered_price_eur"]
        current_label = LABEL_BY_STATUS.get(row["quote_status"], "Ei tarjousta")
        price_key = f"price-{row['external_id']}-{offered}"

        st.subheader(row["external_id"])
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
            quote_label = st.selectbox(
                "Tarjouksen tila",
                STATUS_OPTIONS,
                index=STATUS_OPTIONS.index(current_label),
                key=f"status-{row['external_id']}-{row['quote_status']}",
            )

        if st.button("Tallenna tarjous"):
            quote_status = CODE_BY_LABEL[quote_label]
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