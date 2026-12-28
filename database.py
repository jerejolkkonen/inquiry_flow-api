import psycopg

from settings import DATABASE_NAME


def connect():
    return psycopg.connect(f"dbname={DATABASE_NAME}")
