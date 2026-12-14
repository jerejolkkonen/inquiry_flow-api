import psycopg

def connect():
    return psycopg.connect("dbname=inquiry_flow")