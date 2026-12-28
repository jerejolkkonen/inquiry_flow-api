from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

ProcessingStatus = Literal[
    "pending",
    "processing",
    "processed",
    "needs_review",
    "failed",
]
QuoteStatus = Literal["sent", "accepted", "rejected"]
EventType = Literal[
    "Häät",
    "Syntymäpäivät",
    "Yritysjuhlat",
    "Valmistujaiset",
    "Muut",
]


class InquiryIn(BaseModel):
    external_id: str | None = None
    received_at: datetime
    raw_message: str = Field(min_length=1)

    @field_validator("raw_message")
    @classmethod
    def strip_message(cls, value):
        text = value.strip()
        if not text:
            raise ValueError("raw_message must not be empty")
        return text

    @field_validator("external_id")
    @classmethod
    def strip_external_id(cls, value):
        if value is None:
            return None
        text = value.strip()
        return text or None


class QuoteUpdate(BaseModel):
    quote_status: QuoteStatus
    offered_price_eur: float = Field(ge=0)


class ReviewUpdate(BaseModel):
    is_gig_inquiry: bool
    event_type: EventType | None = None
    event_date: date | None = None
    event_city: str | None = None
    guest_count: str | None = None
    first_name: str | None = None
    last_name: str | None = None


class InquiryCreated(BaseModel):
    inquiry_id: int
    external_id: str
    processing_status: ProcessingStatus


class InquiryListItem(BaseModel):
    inquiry_id: int
    external_id: str
    processing_status: ProcessingStatus
    event_type: str | None = None
    event_city: str | None = None
    event_date: date | None = None
    guest_count: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    total_distance_km: int | None = None
    estimated_price_eur: float | None = None
    quote_status: str | None = None
    offered_price_eur: float | None = None
    customer_id: int | None = None
    attempt_count: int


class InquiryDetail(InquiryListItem):
    raw_message: str
    last_error: str | None = None
    is_gig_inquiry: bool | None = None


class QuoteSaved(BaseModel):
    external_id: str
    quote_status: str
    offered_price_eur: float | None = None


class ReviewSaved(BaseModel):
    external_id: str
    processing_status: ProcessingStatus
    estimated_price_eur: float | None = None


class InquiryDeleted(BaseModel):
    external_id: str
    deleted: bool


class InquiryRetried(BaseModel):
    inquiry_id: int
    external_id: str
    processing_status: ProcessingStatus
    attempt_count: int
