ALTER TABLE inquiries
ADD COLUMN attempt_count integer NOT NULL DEFAULT 0,
ADD COLUMN last_error text,
ADD CONSTRAINT inquiries_attempt_count_nonnegative
    CHECK (attempt_count >= 0);