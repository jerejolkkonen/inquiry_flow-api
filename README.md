# InquiryFlow API

InquiryFlow API is a portfolio backend for fictional party-band gig inquiries. It stores free-text messages in PostgreSQL, extracts the event details with Gemini, and calculates a price estimate from the driving distance. A Streamlit interface is used to browse inquiries, correct incomplete ones, and record quotes.

All customers, messages and events are synthetic test data.

## Features

- Receives inquiries through a FastAPI API and stores the original message
- Extracts the event type, date, city, guest count, and customer name from Finnish text
- Calculates a price estimate from the round-trip driving distance
- Sends incomplete messages to manual review instead of guessing missing details
- Retries technical errors and marks the inquiry `failed` after three attempts
- Keeps processing status, price estimate, and quote separate
- Accepts a new inquiry from the user interface and can delete a selected inquiry
- Filters inquiries by event type, city, processing status, quote status, price, and event date
- Reports inquiries by status, city, event type, and month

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
2. The processing worker takes one pending inquiry at a time, marks it `processing`, and asks Gemini to extract the details. When the queue is empty, it waits and checks again.
3. A complete inquiry is priced and marked `processed`. An inquiry with missing details is marked `needs_review`.
4. A user can add an inquiry, correct `needs_review` inquiries, and record quotes in Streamlit.

## Technology

- Python 3.12
- PostgreSQL 18
- FastAPI
- psycopg
- Google Gemini for extracting event details
- Google Routes for driving distance
- Streamlit
- pytest

## Setup

The commands below can be run from the project folder. The scripts also find the project files when they are started from another folder.

### 1. Install the dependencies

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### 2. Add the API keys

Create a `.env` file in the project folder:

```
GEMINI_API_KEY=your_key
GOOGLE_MAPS_API_KEY=your_key
```

The keys are needed for processing inquiries and for pricing a corrected inquiry. The tests do not need them. `.env` is not committed.

### 3. Create the database

PostgreSQL must be running locally.

```bash
createdb inquiry_flow
psql -d inquiry_flow -f sql/create_tables.sql
```

The file creates five tables: `customers`, `inquiries`, `inquiry_extractions`, `price_estimates`, and `quotes`. Run it once.

If the database already exists from an earlier version, apply the matching files in `sql/migrations/`. `001_add_retry_fields.sql` adds retry tracking. `002_align_distance_and_quote_status.sql` stores distances as whole kilometres and limits quote statuses to `sent`, `accepted`, and `rejected`. A new database created from `sql/create_tables.sql` does not need these files.

### 4. Import the seed data

```bash
python scripts/import_inquiries.py
```

The import adds the 100 inquiries in `data/seed/inquiries.json` as `pending`. Each `external_id` is inserted once, so running the command again does not create duplicates.

## Run

Start the API in the first terminal:

```bash
python -m uvicorn main:app --reload
```

The interactive API documentation is at http://127.0.0.1:8000/docs.

Start the user interface in a second terminal:

```bash
streamlit run Tarjouspyynnot.py
```

The interface opens at http://localhost:8501.

Start the processing worker in a third terminal:

```bash
python scripts/process_pending.py
```

The worker processes pending inquiries one at a time. It marks the inquiry `processing`, calls Gemini and Google Routes, waits five seconds between inquiries, and checks the queue again every five seconds when it is empty. If the worker stops during processing, the next start returns those inquiries to `pending`. Stop it with Ctrl+C. After the seed import, the queue contains all 100 inquiries.

You can also send 1 to 10 synthetic inquiries from a fourth terminal:

```bash
python scripts/simulate_inquiry.py 1
```

The simulator sends them to `POST /inquiries`. The same route is used when an inquiry is added in the user interface.

## Processing rules

- An inquiry needs a date, city, event type, and full name before it is priced. Otherwise it is marked `needs_review`.
- The distance is the sum of the round trips from Jyväskylä and Lappeenranta to the event city, rounded to whole kilometres and stored as an integer. When the event is in one of these cities, that trip is 0 km.
- The price includes fixed costs and fuel, and is rounded up to the next 20 euros.
- If Gemini or Google Routes raises an error, the inquiry returns to `pending`. After three attempts it is marked `failed`.
- The processing worker does not create quotes. A price estimate is not an offer to the customer. A quote can be saved only for a `processed` inquiry. The stored quote statuses are `sent`, `accepted`, and `rejected`.

## User interface

The pages call the API over HTTP and do not connect to PostgreSQL.

- **Tarjouspyynnöt** lists inquiries newest first and filters them by event type, city, processing status, event year, event month, and quote status. A new inquiry can be added as a free-text message. Selecting a row shows the original message. A `needs_review` inquiry can be corrected, a `failed` inquiry can be returned to the queue, and a quote can be recorded for a `processed` inquiry. The quote statuses in the interface are no quote, sent, accepted, and rejected. Missing values are shown as empty cells. Any selected inquiry can be deleted. The list refreshes every five seconds, so a processed inquiry leaves the `pending` filter without a manual page reload.
- **Analytiikka** shows inquiries by processing status, quote status, city, event type, and month. City, event type, and month also have bar charts. The month chart uses Finnish month names. Each chart table is under a dropdown, with Finnish column names. The monthly total is shown as `Yhteensä` without column names, directly under the month table.

## API

| Route | Purpose |
| --- | --- |
| `POST /inquiries` | Stores a new message as `pending` and returns `201`. Without an `external_id`, the API assigns the next number, such as `inq-101` |
| `GET /inquiries` | Lists inquiries |
| `GET /inquiries/{external_id}` | Returns one inquiry with its message, details, price estimate, and quote |
| `PATCH /inquiries/{external_id}/review` | Saves corrected details for a `needs_review` inquiry and prices it when complete |
| `POST /inquiries/{external_id}/retry` | Returns a `failed` inquiry to the queue and resets its attempt count |
| `PATCH /inquiries/{external_id}/quote` | Creates or updates the quote status and offered price for a `processed` inquiry |
| `DELETE /inquiries/{external_id}` | Deletes the inquiry and its extracted details, price estimate, and quote |
| `GET /customers` | Lists customers |
| `GET /customers/{customer_id}/inquiries` | Lists the inquiries of one customer |
| `GET /status` | Counts inquiries by processing status and quote status |
| `GET /analytics/gigs-by-city` | Counts priced inquiries by city |
| `GET /analytics/gigs-by-event-type` | Counts priced inquiries by event type |
| `GET /analytics/inquiries-by-month` | Counts inquiries by arrival month |
| `GET /analytics/price-summary` | Returns the count, average, and total of price estimates |

`GET /inquiries` accepts these optional parameters:

- Filters: `event_city`, `event_type`, `processing_status`, `quote_status`, `min_price`, `max_price`, `event_date_from`, `event_date_to`, `event_year`, `event_month`, `event_day`
- `quote_status=none` returns inquiries that do not have a quote yet
- Pagination: `limit` from 1 to 1000, and `offset` from 0
- Sorting: `sort` with `inquiry_id`, `received_at`, `event_date`, or `estimated_price_eur`

## SQL reports

```bash
psql -d inquiry_flow -f sql/reports/gigs_by_city.sql
psql -d inquiry_flow -f sql/reports/count_by_processing_status.sql
```

## Tests

```bash
python -m pytest
```

The tests cover price rounding, the simulator limit, date filters, the quote-status filter, consecutive inquiry numbers, deletion, manual review, retry rules, empty messages, and that the worker keeps checking an empty queue. They do not call Gemini or Google Routes.

The API tests need the local `inquiry_flow` database with the seed data imported. They delete the rows they create. The API server does not need to be running.

## Seed data

The seed file is included in the repository. It can be generated again with:

```bash
python scripts/generate_seed.py
```

The same command always produces the same 100 inquiries. Some messages leave out the date or the city on purpose, so that manual review can be demonstrated.
