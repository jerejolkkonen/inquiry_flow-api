from typing import Literal
from datetime import datetime

from pydantic import BaseModel

class InquiryIn(BaseModel):
    external_id: str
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