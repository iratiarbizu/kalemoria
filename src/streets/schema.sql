-- Tables of the Streets & People service.
-- load_data.py runs this file every time the service starts: the files in data/ are
-- the original, and the database is a copy that can always be rebuilt from them.
DROP TABLE IF EXISTS street, honoree, place, district, city;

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

-- The people and saints that give their name to one or more streets.
CREATE TABLE honoree (
    id           integer PRIMARY KEY, -- the number of the Wikidata id: Q204503 is 204503
    wikidata_qid text NOT NULL UNIQUE,
    name         text NOT NULL,
    -- Empty when Wikidata does not know them.
    gender       text,
    birth        integer,
    death        integer,
    occupations  text[] NOT NULL,
    bio          text NOT NULL,
    photo        text, -- address in Wikimedia Commons, empty when there is none
    sources      jsonb NOT NULL
);

-- The places that give their name to a street. The few events and groups are here too,
-- because they have the same data: no gender, no dates of birth and death.
CREATE TABLE place (
    id           integer PRIMARY KEY,
    wikidata_qid text NOT NULL UNIQUE,
    name         text NOT NULL,
    bio          text NOT NULL,
    photo        text, -- address in Wikimedia Commons, empty when there is none
    sources      jsonb NOT NULL
);

CREATE TABLE street (
    id          text PRIMARY KEY,
    city_id     integer NOT NULL REFERENCES city,
    district_id integer REFERENCES district,
    name        text NOT NULL,
    name_eu     text,
    -- OpenStreetMap cuts a street into several pieces, so one line is not enough.
    geom        geometry(MultiLineString, 4326) NOT NULL,
    category     text NOT NULL CHECK (category IN ('person', 'saint', 'place', 'event', 'other')),
    -- A street has a honouree or a place, never both. Both are empty when we found no story.
    honoree_id   integer REFERENCES honoree,
    place_id     integer REFERENCES place,
    match_method text,                       -- wikidata_score, ai or not_found
    confidence   real,                       -- from 0 to 1
    verified     boolean NOT NULL DEFAULT false, -- true only when a person has checked it
    CHECK (honoree_id IS NULL OR place_id IS NULL)
);

-- Makes "which streets are in this part of the map?" fast.
CREATE INDEX street_geom_index ON street USING gist (geom);
