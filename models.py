from datetime import date
from typing import Literal

from pydantic import BaseModel


class GigInquiry(BaseModel):
    is_gig_inquiry: bool
    event_type: Literal[
        "Häät",
        "Syntymäpäivät",
        "Yritysjuhlat",
        "Valmistujaiset",
        "Muut",
    ] | None = None
    customer_name: str | None = None
    guest_count: str | None = None
    event_date: date | None = None
    event_city: str | None = None
