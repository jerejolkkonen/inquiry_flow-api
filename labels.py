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

PROCESSING_LABELS = {
    "pending": "Odottaa",
    "processing": "Käsittelyssä",
    "processed": "Käsitelty",
    "needs_review": "Tarkistettava",
    "failed": "Epäonnistui",
}

QUOTE_LABELS = {
    "none": "Ei tarjousta",
    "sent": "Lähetetty",
    "accepted": "Hyväksytty",
    "rejected": "Hylätty",
}

ANALYTICS_HEADERS = {
    "event_city": "Kaupunki",
    "event_type": "Tapahtumatyyppi",
    "gigs": "Tarjouspyynnöt",
    "month": "Kuukausi",
    "inquiries": "Tarjouspyynnöt",
}

TABLE_HEADERS = {
    "first_name": "Etunimi",
    "last_name": "Sukunimi",
    "event_type": "Tapahtumatyyppi",
    "event_city": "Kaupunki",
    "event_date": "Päivämäärä",
    "guest_count": "Vierasmäärä",
    "processing_status": "Käsittelyn tila",
    "quote_status": "Tarjouksen tila",
    "estimated_price_eur": "Hinta-arvio",
    "offered_price_eur": "Tarjottu hinta",
    "total_distance_km": "Meno-paluu km",
    "attempt_count": "Yritykset",
    "inquiry_id": "inquiry_id",
    "external_id": "external_id",
    "customer_id": "customer_id",
}
