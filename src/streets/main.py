"""Streets & People service: streets, honourees and statistics."""

from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Query

import queries
from database import query

app = FastAPI(
    title="Kalemoria - Streets & People service",
    description="Private service. The browser reaches it through the gateway, under /api.",
    version="1.0.0",
)

# FastAPI rejects any other value with a 422 error, before our code runs.
Category = Literal["person", "saint", "place", "event", "other"]
Gender = Literal["female", "male"]
Year = Annotated[int | None, Query(ge=-1000, le=2100)]


@app.get("/health")
def health():
    """Check that the service can query PostgreSQL and that PostGIS is installed."""
    # If the query fails, FastAPI answers with a 500 error and the gateway reports "down".
    query("SELECT postgis_version()")
    return {"status": "ok", "dataStore": "PostgreSQL + PostGIS"}


@app.get("/streets")
def get_streets(
    bbox: str | None = None,
    category: Annotated[list[Category] | None, Query()] = None,
    gender: Gender | None = None,
    fromYear: Year = None,
    toYear: Year = None,
):
    """Streets for the map, in GeoJSON. All the filters are optional and can be combined."""
    west, south, east, north = read_bbox(bbox)
    filters = {
        "category": category,
        "gender": gender,
        "from_year": fromYear,
        "to_year": toYear,
        "west": west,
        "south": south,
        "east": east,
        "north": north,
    }
    streets = query(queries.STREETS, filters)
    return {"type": "FeatureCollection", "features": [to_feature(street) for street in streets]}


@app.get("/streets/{id}")
def get_street(id: str):
    """One street with the story of its honouree or its place."""
    street = find_one(queries.STREET, id)
    # A street has one of the two, or none when we found no story.
    honoree_id = street.pop("honoree_id")
    place_id = street.pop("place_id")
    street["honoree"] = find_one(queries.HONOREE, honoree_id) if honoree_id else None
    street["place"] = find_one(queries.PLACE, place_id) if place_id else None
    # How we found the story, so that the user can judge how reliable it is.
    street["match"] = {
        "method": street.pop("match_method"),
        "confidence": street.pop("confidence"),
        "verified": street.pop("verified"),
    }
    return street


@app.get("/honorees/{id}")
def get_honoree(id: int):
    """One person or saint, with all the streets that have their name."""
    honoree = find_one(queries.HONOREE, id)
    honoree["streets"] = query(queries.STREETS_OF_HONOREE, {"id": id})
    return honoree


@app.get("/stats")
def get_stats(groupBy: Literal["district"] = "district"):
    """Number of streets, stories, women and men in each district."""
    return query(queries.STATS_BY_DISTRICT)


def read_bbox(bbox):
    """The corners of the visible map: "-1.65,42.81,-1.64,42.82" -> four numbers."""
    if bbox is None:
        return [None, None, None, None]
    try:
        west, south, east, north = [float(number) for number in bbox.split(",")]
    except ValueError:
        raise HTTPException(422, "bbox must be four numbers: west,south,east,north")
    return [west, south, east, north]


def to_feature(street):
    """GeoJSON is the format that the map understands: a shape plus its properties."""
    return {"type": "Feature", "geometry": street.pop("geometry"), "properties": street}


def find_one(sql, id):
    rows = query(sql, {"id": id})
    if not rows:
        raise HTTPException(404, f"Not found: {id}")
    return rows[0]
