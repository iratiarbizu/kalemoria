"""Rebuild the PostgreSQL tables from the files in data/. Runs when the service starts."""

import json
import os
from pathlib import Path

import psycopg
import shapefile

FOLDER = Path(__file__).parent

INSERT_CITY = "INSERT INTO city VALUES (1, 'Pamplona / Iruña', 'Q10282', 344401)"

# The City Council file measures in metres (system 25830). The map needs longitude and
# latitude (system 4326), so PostGIS converts the coordinates.
INSERT_DISTRICT = """
    INSERT INTO district (id, city_id, name, geom)
    VALUES (%s, 1, %s, ST_Multi(ST_Transform(ST_SetSRID(ST_GeomFromGeoJSON(%s), 25830), 4326)))
"""

INSERT_STREET = """
    INSERT INTO street (id, city_id, name, name_eu, geom)
    VALUES (%s, 1, %s, %s, ST_GeomFromGeoJSON(%s))
"""

# OpenStreetMap gives every street that touches Pamplona, even if most of it is in the
# next town. We delete those streets and cut the others at the border.
DELETE_STREETS_OF_OTHER_TOWNS = """
    DELETE FROM street
    WHERE ST_Length(ST_Intersection(geom, (SELECT ST_Union(geom) FROM district)))
          < 0.2 * ST_Length(geom)
"""
CUT_AT_CITY_BORDER = """
    UPDATE street SET geom = ST_Multi(ST_CollectionExtract(
        ST_Intersection(geom, (SELECT ST_Union(geom) FROM district)), 2))
"""

# A street can cross several districts: we choose the one that contains most of it.
ASSIGN_DISTRICTS = """
    UPDATE street SET district_id = (
        SELECT district.id
        FROM district
        WHERE ST_Intersects(district.geom, street.geom)
        ORDER BY ST_Length(ST_Intersection(district.geom, street.geom)) DESC
        LIMIT 1
    )
"""


def read_districts():
    """Official districts of the Ayuntamiento de Pamplona, in Shapefile format."""
    with shapefile.Reader(FOLDER / "data" / "URBA_Pol_Barrios.zip", encoding="latin-1") as reader:
        return [
            (item.record["ID_N"], item.record["BARRIO"], json.dumps(item.shape.__geo_interface__))
            for item in reader.shapeRecords()
        ]


def read_streets():
    text = (FOLDER / "data" / "streets.geojson").read_text(encoding="utf-8")
    return [
        (
            feature["id"],
            feature["properties"]["name"],
            feature["properties"]["name_eu"],
            json.dumps(feature["geometry"]),
        )
        for feature in json.loads(text)["features"]
    ]


def load(connection):
    connection.execute((FOLDER / "schema.sql").read_text(encoding="utf-8"))
    connection.execute(INSERT_CITY)
    for district in read_districts():
        connection.execute(INSERT_DISTRICT, district)
    for street in read_streets():
        connection.execute(INSERT_STREET, street)
    connection.execute(DELETE_STREETS_OF_OTHER_TOWNS)
    connection.execute(CUT_AT_CITY_BORDER)
    connection.execute(ASSIGN_DISTRICTS)


if __name__ == "__main__":
    # One transaction: if something fails, the previous tables stay as they were.
    with psycopg.connect(os.environ["DATABASE_URL"]) as connection:
        load(connection)
        streets = connection.execute("SELECT count(*) FROM street").fetchone()[0]
        districts = connection.execute("SELECT count(*) FROM district").fetchone()[0]
    print(f"Loaded {streets} streets and {districts} districts")
