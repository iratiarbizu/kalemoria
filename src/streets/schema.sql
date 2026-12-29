-- Tables of the Streets & People service.
-- load_data.py runs this file every time the service starts: the files in data/ are
-- the original, and the database is a copy that can always be rebuilt from them.
DROP TABLE IF EXISTS street, district, city;

CREATE TABLE city (
    id              integer PRIMARY KEY,
    name            text NOT NULL,
    wikidata_qid    text NOT NULL,
    osm_relation_id bigint NOT NULL
);

CREATE TABLE district (
    id      integer PRIMARY KEY,
    city_id integer NOT NULL REFERENCES city,
    name    text NOT NULL,
    geom    geometry(MultiPolygon, 4326) NOT NULL
);

CREATE TABLE street (
    id          text PRIMARY KEY,
    city_id     integer NOT NULL REFERENCES city,
    district_id integer REFERENCES district,
    name        text NOT NULL,
    name_eu     text,
    -- OpenStreetMap cuts a street into several pieces, so one line is not enough.
    geom        geometry(MultiLineString, 4326) NOT NULL
);

-- Makes "which streets are in this part of the map?" fast.
CREATE INDEX street_geom_index ON street USING gist (geom);
