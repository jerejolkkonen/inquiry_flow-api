from typing import Literal
from datetime import date, datetime

from pydantic import BaseModel

class InquiryIn(BaseModel):
    external_id: str | None = None
    received_at: datetime
    raw_message: str

class QuoteUpdate(BaseModel):
    quote_status: Literal[
        "not_created",
        "draft",
        "sent",
        "accepted",
        "rejected",
        "expired",
    ]
    offered_price_eur: float

class ReviewUpdate(BaseModel):
    is_gig_inquiry: bool
    event_type: Literal[
        "Häät",
        "Syntymäpäivät",
        "Yritysjuhlat",
        "Valmistujaiset",
        "Muut",
    ] | None = None
    event_date: date | None = None
    event_city: str | None = None
    guest_count: str | None = None
    first_name: str | None = None
    last_name: str | None = None