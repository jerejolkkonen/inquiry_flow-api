# InquiryFlow API

InquiryFlow API is a portfolio backend for fictional party-band gig inquiries. The messages are stored in PostgreSQL. A later background process will extract the event details and calculate a price estimate.

All customers, messages and events are synthetic test data.

## Technology

- Python 3.12
- PostgreSQL 18
- SQL

No third-party Python packages are installed yet. The API, database access library, and import script come in later steps.

## Current progress

- [x] Generate 100 synthetic inquiries with stable ids and arrival times
- [x] Save the seed data in `data/seed/inquiries.json`
- [x] Design the database in `sql/create_tables.sql`
- [x] Create the local database `inquiry_flow`
- [ ] Import the JSON file into PostgreSQL
- [ ] Receive a new inquiry through the API
- [ ] Process pending inquiries in a background process
- [ ] Extract event details and calculate a price estimate

## Database

PostgreSQL must be running locally. For an empty database:

```bash
createdb inquiry_flow
psql -d inquiry_flow -f sql/create_tables.sql
```

The file creates five tables: customers, inquiries, inquiry_extractions, price_estimates, and quotes. Processing status and quote status are stored separately.

Run the schema file once. If the tables already exist, PostgreSQL reports already exists.

## Seed data

From the project folder, with the virtual environment active:

```bash
source .venv/bin/activate
python scripts/generate_seed.py
```

The script writes 100 inquiries to `data/seed/inquiries.json`. The same command always produces the same file. Each record has an `external_id`, a `received_at` timestamp, and the original `raw_message`.

Arrival times fall between 6 January 2026 and 24 October 2026. Some gigs are in the past, some are still ahead, and some messages leave out the date or the city.