# InquiryFlow API

InquiryFlow API is a portfolio backend for fictional party-band gig inquiries. It stores free-text messages in PostgreSQL, extracts the event details with Gemini, and calculates a price estimate from the driving distance. A Streamlit interface is used to browse inquiries, correct incomplete ones, and record quotes.

All customers, messages, and events are synthetic test data. The messages and the user interface are in Finnish.

[How it works](#how-it-works) · [Database schema](#database-schema) · [Analytics](#analytics) · [Setup](#setup) · [API](#api) · [Tests](#tests)

<p align="center">
  <img src="docs/images/inquiries.png" alt="Streamlit inquiry list with filters for event type, city, processing status, year, month and quote status">
</p>

## How it works

```mermaid
flowchart LR
    seed[Seed data] --> import[Import script] --> db[(PostgreSQL)]
    sim[Simulator] --> api[FastAPI]
    ui[Streamlit] <--> api
    api <--> db
    db <--> worker[Processing worker]
    worker --> gemini[Gemini]
    worker --> routes[Google Routes]
```

1. A new inquiry is stored as `pending`.
2. The worker marks it `processing` and asks Gemini to extract the event type, date, city, guest count, and customer name.
3. If the event type, date, city, and full name are found, the inquiry is priced and marked `processed`. Otherwise it is marked `needs_review` and a user fills in the missing details.
4. A technical error returns the inquiry to `pending`. After three failed attempts it is marked `failed`, and a user can return it to the queue.
5. A user can record a quote for a `processed` inquiry as `sent`, `accepted`, or `rejected`.

The price consists of fixed costs and fuel for the round trips from Jyväskylä and Lappeenranta to the event city. It is rounded up to the next 20 euros.

### Example inquiry

In `inq-112`, the customer asks about a graduation party in Helsinki for 70–100 guests. The worker calculates an estimate of €1,700. The user can adjust the amount before recording the quote as sent.

<p align="center">
  <img src="docs/images/price-estimate.png" alt="Original Finnish message for inq-112, the €1,700 estimate and a quote for the same amount marked as sent">
</p>

## Database schema

PostgreSQL stores the original message in `inquiries`. The API uses `external_id` to look up an inquiry. Its internal key, `inquiry_id`, links the message to the extracted details, price estimate and quote.

```mermaid
erDiagram
    customers |o..o{ inquiries : submits
    inquiries ||--o| inquiry_extractions : produces
    inquiries ||..o| price_estimates : has
    inquiries ||..o| quotes : receives

    customers {
        bigint customer_id PK
        text first_name
        text last_name
        timestamptz created_at
    }

    inquiries {
        bigint inquiry_id PK
        text external_id UK
        bigint customer_id FK
        text raw_message
        text processing_status
        timestamptz received_at
        timestamptz created_at
        integer attempt_count
        text last_error
    }

    inquiry_extractions {
        bigint inquiry_id PK, FK
        boolean is_gig_inquiry
        text event_type
        date event_date
        text event_city
        text guest_count
        text first_name
        text last_name
        timestamptz created_at
    }

    price_estimates {
        bigint price_estimate_id PK
        bigint inquiry_id FK, UK
        integer total_distance_km
        numeric estimated_price_eur
    }

    quotes {
        bigint quote_id PK
        bigint inquiry_id FK, UK
        text quote_status
        numeric offered_price_eur
    }
```

An inquiry can exist before the worker identifies the customer. Each inquiry can have at most one extraction, one estimate and one quote. See [the PostgreSQL schema](sql/create_tables.sql) for the full constraints.

## Design choices

- **The interface and the simulator use the API, not the database.** Validation and business rules are in one place, whichever client sends the request.
- **Processing runs in a separate worker.** Gemini and Google Routes can be slow or fail. The API can store a message and respond without waiting for them.
- **Missing details are never guessed.** An incomplete message needs a person, while a technical error can be retried, so they have different statuses.
- **A price estimate is not a quote.** The estimate is calculated automatically, but a user decides the offered price. They are stored in separate tables.
- **`external_id` is unique.** Importing the same data again does not create duplicates.

## Analytics

The dashboard tracks processing and quote statuses separately. In the example below, 94 inquiries have been processed and 16 need review. The city and event charts count only inquiries with a price estimate. The monthly chart counts all inquiries by the date they arrived.

<p align="center">
  <img src="docs/images/analytics.png" alt="Inquiry and quote status counts, priced inquiries by city and event type, and incoming inquiries by month">
</p>

The [analytics routes](routers/analytics.py) contain the SQL queries behind the charts.

## Technology

Python 3.12, PostgreSQL 18, FastAPI, Pydantic, psycopg, Streamlit, pytest, Google Gemini, and Google Routes.

## Setup

Run the commands from the project folder. PostgreSQL must be running locally.

1. Install the dependencies:

   ```bash
   python3.12 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   ```

2. Create a `.env` file for the API keys. It is not committed.

   ```
   GEMINI_API_KEY=your_key
   GOOGLE_MAPS_API_KEY=your_key
   ```

3. Create the database and its tables:

   ```bash
   createdb inquiry_flow
   psql -d inquiry_flow -f sql/create_tables.sql
   ```

   The files in `sql/migrations/` are only for updating a database created with an earlier version.

4. Import the 100 seed inquiries:

   ```bash
   python scripts/import_inquiries.py
   ```

## Run

Start each part in its own terminal, with the virtual environment activated:

```bash
python -m uvicorn main:app --reload
```

```bash
streamlit run Tarjouspyynnot.py
```

```bash
python scripts/process_pending.py
```

The interface opens at http://localhost:8501. The worker checks the queue every five seconds until it is stopped with Ctrl+C. It calls Gemini for every pending inquiry, so after the seed import it processes all 100.

To send 1 to 10 new synthetic inquiries through the API:

```bash
python scripts/simulate_inquiry.py 1
```

## API

The main routes are listed below. All routes and parameters are documented at http://127.0.0.1:8000/docs when the API is running.

| Route | Purpose |
| --- | --- |
| `POST /inquiries` | Stores a new message as `pending` |
| `GET /inquiries` | Lists inquiries with filters, sorting, and pagination |
| `PATCH /inquiries/{external_id}/review` | Saves corrected details and prices the inquiry when complete |
| `POST /inquiries/{external_id}/retry` | Returns a `failed` inquiry to the queue |
| `PATCH /inquiries/{external_id}/quote` | Saves the quote status and offered price |
| `GET /analytics/gigs-by-city` | Counts priced inquiries by city |

![FastAPI Swagger UI listing customer, inquiry, quote, status and analytics endpoints](docs/images/swagger-ui.png)

Example SQL reports are in [sql/reports/](sql/reports/).

## Tests

```bash
python -m pytest
```

The tests cover the API, pricing, the simulator, and the worker loop. They do not call Gemini or Google Routes. The API tests use the local `inquiry_flow` database and delete the rows they create. Stop the worker before running them, because it could pick up a test inquiry and call Gemini.
