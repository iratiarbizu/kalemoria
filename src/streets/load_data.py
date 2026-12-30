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
    INSERT INTO street (id, city_id, name, name_eu, geom, category, honoree_id, place_id,
                        match_method, confidence)
    VALUES (%s, 1, %s, %s, ST_GeomFromGeoJSON(%s), %s, %s, %s, %s, %s)
"""

INSERT_HONOREE = """
    INSERT INTO honoree (id, wikidata_qid, name, gender, birth, death, occupations, bio, photo,
                         sources)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

INSERT_PLACE = """
    INSERT INTO place (id, wikidata_qid, name, bio, photo, sources) VALUES (%s, %s, %s, %s, %s, %s)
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


def read_json(file_name):
    return json.loads((FOLDER / "data" / file_name).read_text(encoding="utf-8"))


def to_id(qid):
    """Q204503 -> 204503. The id is always the same, even if we load the data again."""
    return int(qid[1:]) if qid else None


def read_honorees():
    return [
        (
            to_id(honoree["qid"]),
            honoree["qid"],
            honoree["name"],
            honoree["gender"],
            honoree["born"],
            honoree["died"],
            honoree["occupations"],
            honoree["bio"],
            honoree["photo"],
            json.dumps(honoree["sources"]),
        )
        for honoree in read_json("stories.json")["honorees"]
    ]


def read_places():
    return [
        (
            to_id(place["qid"]),
            place["qid"],
            place["name"],
            place["bio"],
            place["photo"],
            json.dumps(place["sources"]),
        )
        for place in read_json("stories.json")["places"]
    ]


def read_streets():
    """Join the shape of each street with its story."""
    stories = {story["id"]: story for story in read_json("stories.json")["streets"]}
    people = {honoree["qid"] for honoree in read_json("stories.json")["honorees"]}
    streets = []
    for feature in read_json("streets.geojson")["features"]:
        story = stories[feature["id"]]
        is_person = story["qid"] in people
        streets.append(
            (
                feature["id"],
                feature["properties"]["name"],
                feature["properties"]["name_eu"],
                json.dumps(feature["geometry"]),
                story["category"],
                to_id(story["qid"]) if is_person else None,
                None if is_person else to_id(story["qid"]),
                story["match_method"],
                story["confidence"],
            )
        )
    return streets


def load(connection):
    connection.execute((FOLDER / "schema.sql").read_text(encoding="utf-8"))
    connection.execute(INSERT_CITY)
    for district in read_districts():
        connection.execute(INSERT_DISTRICT, district)
    for honoree in read_honorees():
        connection.execute(INSERT_HONOREE, honoree)
    for place in read_places():
        connection.execute(INSERT_PLACE, place)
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
        honorees = connection.execute("SELECT count(*) FROM honoree").fetchone()[0]
        places = connection.execute("SELECT count(*) FROM place").fetchone()[0]
        stories = connection.execute("SELECT count(honoree_id) + count(place_id) FROM street").fetchone()[0]
    print(f"Loaded {streets} streets, {districts} districts, {honorees} honourees and {places} places")
    print(f"{stories} streets have a story")
