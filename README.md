# InquiryFlow API

InquiryFlow API is a portfolio backend for fictional party-band gig inquiries. The messages are stored in PostgreSQL. A separate command extracts the event details and calculates a price estimate.

All customers, messages and events are synthetic test data.

## Technology

- Python 3.12
- PostgreSQL 18
- FastAPI
- psycopg
- Google Gemini for extracting event details
- Google Routes for driving distance
- pytest
- Streamlit

Dependencies are listed in `requirements.txt`. API keys stay in `.env` and are not committed.

## Current progress

- [x] Generate 100 synthetic inquiries with stable ids and arrival times
- [x] Save the seed data in `data/seed/inquiries.json`
- [x] Design the database in `sql/create_tables.sql`
- [x] Create the local database `inquiry_flow`
- [x] Import the JSON file into PostgreSQL
- [x] Receive a new inquiry through the API
- [x] Process one pending inquiry at a time
- [x] Extract event details and calculate a price estimate when the message is complete
- [x] Mark a technical failure as `failed` so the same row does not block the queue
- [x] Create a customer when the message contains a first name and a last name
- [x] Retry a technical error and mark the inquiry `failed` after three attempts
- [x] Report the number of priced gigs by city
- [x] Simulate 1 to 10 new inquiries through the API
- [x] Split the FastAPI app into routers, schemas, and a database connection
- [x] List, filter, sort, and paginate inquiries through the API
- [x] List customers and their inquiries through the API
- [x] Create or update a quote through PATCH
- [x] Return processing status and analytics through the API
- [x] Retry a failed inquiry through the API
- [x] Browse inquiries, customers, analytics, and queue status in Streamlit

## Database

PostgreSQL must be running locally. For an empty database:

```bash
createdb inquiry_flow
psql -d inquiry_flow -f sql/create_tables.sql
```

The file creates five tables: customers, inquiries, inquiry_extractions, price_estimates, and quotes. Processing status and quote status are stored separately.

Run the schema file once. If the tables already exist, PostgreSQL reports already exists.
An existing database created before retry tracking received the same columns from `sql/migrations/001_add_retry_fields.sql`.

## Seed data

From the project folder, with the virtual environment active:

```bash
source .venv/bin/activate
python scripts/generate_seed.py
```

The script writes 100 inquiries to `data/seed/inquiries.json`. The same command always produces the same file. Each record has an `external_id`, a `received_at` timestamp, and the original `raw_message`.

Arrival times fall between 6 January 2026 and 24 October 2026. Some gigs are in the past, some are still ahead, and some messages leave out the date or the city.

## Install

From the project folder:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```
Create a .env file with GEMINI_API_KEY and GOOGLE_MAPS_API_KEY. .env is not committed.

## Import

```bash
python scripts/import_inquiries.py
```
The import inserts each `external_id` once. Running it again does not create duplicates. The command prints how many new rows it inserted.

## API

Start the server in its own terminal:

```bash
python -m uvicorn main:app --reload
```
Open http://127.0.0.1:8000/docs

The API is split across `main.py`, `database.py`, `schemas.py`, and `routers/`.

- `POST /inquiries` stores the original message as pending.
- `GET /inquiries` lists inquiries. Optional filters: `event_city`, `event_type`, `processing_status`, `min_price`, `max_price`, `event_date_from`, `event_date_to`. The city filter ignores letter case. Pagination: `limit` and `offset`. Sort: `inquiry_id`, `received_at`, `event_date`, or `estimated_price_eur`.
- `GET /inquiries/{external_id}` returns one inquiry with extracted details, the price estimate, and the quote when those rows exist.
- `PATCH /inquiries/{external_id}/quote` creates or updates the quote status and offered price. It does not change the price estimate.
- `GET /customers` lists customers.
- `GET /customers/{customer_id}/inquiries` lists inquiries for one customer.
- `GET /status` counts inquiries by processing status.
- `GET /analytics/gigs-by-city` counts priced gigs by city.
- `GET /analytics/price-summary` returns the count, average, and total of price estimates.
- `GET /analytics/gigs-by-event-type` counts priced gigs by event type.
- `GET /analytics/inquiries-by-month` counts inquiries by arrival month.
- `GET /analytics/acceptance-rate` returns accepted quotes, rejected quotes, and the acceptance rate. The rate is null when no quote has been accepted or rejected.

## User interface

With the API server running:
```bash
streamlit run Tarjouspyynnot.py
```
Open http://localhost:8501

The pages call the FastAPI routes over HTTP. They do not connect to PostgreSQL.

Tarjouspyynnöt lists and filters inquiries. Selecting a row shows that inquiry's quote. The offered price can be typed or copied from the price estimate, and the quote status can be set. Saving calls `PATCH /inquiries/{external_id}/quote`.
Yleiskatsaus shows processing counts and the price summary as tables.
Asiakkaat lists customers and their inquiries.
Analytiikka shows city, event type, month, and acceptance-rate reports as tables.
Tila shows the queue and can retry a failed inquiry.

## Process pending inquiries

In a second terminal:

```bash
python scripts/process_pending.py
```
The command processes one pending inquiry, waits five seconds, and stops when none remain. It takes the pending row with the smallest inquiry_id. It asks Gemini to extract the event. A first name and a last name create a new customer for that inquiry. A complete gig inquiry is marked processed, then priced from the round-trip distance between Jyväskylä, Lappeenranta and the event city. A missing driving distance is stored as 0 km. The price is rounded up to the next 20 euros. A message with a missing date, city, event type, or full name is marked needs_review and is not priced. The command does not create a quote. If Gemini or Google Routes raises an error, the partial save is rolled back. The inquiry returns to pending and the attempt count increases. After three attempts it is marked failed.

## Simulate new inquiries

With the API server running in another terminal:

```bash
python scripts/simulate_inquiry.py 1
```
The number is how many synthetic inquiries to send, from 1 to 10. Each inquiry gets its own external_id. The script sends them to POST /inquiries and does not write to the database itself. Each message has its own name, event, city, date, and guest count.

## Reports

Count priced gigs by city:

```bash
psql -d inquiry_flow -f sql/reports/gigs_by_city.sql
```

Processing status counts are also available from `GET /status`. Priced gigs by city are also available from `GET /analytics/gigs-by-city`.

## Tests

```bash
python -m pytest
```
The tests check price rounding, that a simulator count above 10 is rejected, and that the API returns status counts, finds `inq-007`, and rejects retrying a processed inquiry. They do not call Gemini or Google Routes. The API tests need the local database `inquiry_flow`. They do not need the uvicorn server.

## Demo

Use two terminals, with the virtual environment active and the database already loaded.
Start the API in the first terminal:

```bash
python -m uvicorn main:app --reload
```

In the second terminal, send one inquiry and process the queue:
```bash
python scripts/simulate_inquiry.py 1
python scripts/process_pending.py
```

Processing calls Gemini and Google Routes. Then count the priced gigs:
```bash
psql -d inquiry_flow -f sql/reports/gigs_by_city.sql
```
The tests do not need the API server:
```bash
python -m pytest
```