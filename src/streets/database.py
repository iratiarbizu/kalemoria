"""The only file of the API that talks to PostgreSQL."""

import os

import psycopg
from psycopg.rows import dict_row


def query(sql, parameters=None):
    """Run a SELECT and return its rows as dictionaries: {"name": "Paseo Sarasate", ...}."""
    # The values travel apart from the SQL text, so nobody can inject SQL in a request.
    with psycopg.connect(
        os.environ["DATABASE_URL"], connect_timeout=3, row_factory=dict_row
    ) as connection:
        return connection.execute(sql, parameters).fetchall()
