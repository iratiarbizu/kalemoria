"""Streets & People service: streets, honourees and statistics."""

import os

import psycopg
from fastapi import FastAPI

DATABASE_URL = os.environ["DATABASE_URL"]

app = FastAPI(title="Kalemoria - Streets & People service")


@app.get("/health")
def health():
    """Check that the service can query PostgreSQL and that PostGIS is installed."""
    # If the query fails, FastAPI answers with a 500 error and the gateway reports "down".
    with psycopg.connect(DATABASE_URL, connect_timeout=3) as connection:
        connection.execute("SELECT postgis_version()")
    return {"status": "ok", "dataStore": "PostgreSQL + PostGIS"}
