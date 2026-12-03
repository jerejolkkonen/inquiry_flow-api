CREATE TABLE customers (
    customer_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    first_name text NOT NULL,
    last_name text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE inquiries (
    inquiry_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    external_id text NOT NULL UNIQUE,
    customer_id bigint REFERENCES customers (customer_id),
    raw_message text NOT NULL,
    processing_status text NOT NULL DEFAULT 'pending',
    received_at timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    attempt_count integer NOT NULL DEFAULT 0,
    last_error text,
    CONSTRAINT inquiries_processing_status_check CHECK (
        processing_status IN (
            'pending',
            'processing',
            'processed',
            'needs_review',
            'failed'
        )
    ),
    CONSTRAINT inquiries_attempt_count_nonnegative
        CHECK (attempt_count >= 0)
);

CREATE TABLE inquiry_extractions (
    inquiry_id bigint PRIMARY KEY REFERENCES inquiries (inquiry_id),
    is_gig_inquiry boolean NOT NULL,
    event_type text,
    event_date date,
    event_city text,
    guest_count text,
    first_name text,
    last_name text,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT inquiry_extractions_event_type_check CHECK (
        event_type IS NULL OR event_type IN (
            'Häät',
            'Syntymäpäivät',
            'Yritysjuhlat',
            'Valmistujaiset',
            'Muut'
        )
    )
);

CREATE TABLE price_estimates (
    price_estimate_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    inquiry_id bigint NOT NULL UNIQUE REFERENCES inquiries (inquiry_id),
    total_distance_km numeric(8, 1) NOT NULL,
    estimated_price_eur numeric (10, 2) NOT NULL
);

CREATE TABLE quotes (
    quote_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    inquiry_id bigint NOT NULL UNIQUE REFERENCES inquiries (inquiry_id),
    quote_status text NOT NULL DEFAULT 'not_created',
    offered_price_eur numeric(10, 2),
    CONSTRAINT quotes_quote_status_check CHECK (
        quote_status IN (
            'not_created',
            'draft',
            'sent',
            'accepted',
            'rejected',
            'expired'
        )
    )
);