import os

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
DATABASE_NAME = os.getenv("DATABASE_NAME", "inquiry_flow")
REQUEST_TIMEOUT = 10
REVIEW_TIMEOUT = 30
