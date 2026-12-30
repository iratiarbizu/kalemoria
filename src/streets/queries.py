"""The SQL of the API.

The names after AS are the ones that the browser receives: name_eu becomes "nameEu".
"""

# One row for each street that passes the filters. A filter that is NULL (not used in the
# request) is always true, so it does not remove any street.
STREETS = """
    SELECT street.id, street.name, name_eu AS "nameEu", category,
           COALESCE(honoree.name, place.name) AS "namedAfter",
           gender, birth AS born, death AS died,
           ST_AsGeoJSON(street.geom, 6)::json AS geometry
    FROM street
    LEFT JOIN honoree ON honoree.id = street.honoree_id
    LEFT JOIN place ON place.id = street.place_id
    WHERE (%(category)s::text[] IS NULL OR category = ANY(%(category)s))
      AND (%(gender)s::text IS NULL OR gender = %(gender)s)
      -- Era: the person was alive in some of these years. When one of the two dates is
      -- unknown we use the other one. Without any date, the street does not appear.
      AND (%(from_year)s::int IS NULL OR COALESCE(death, birth) >= %(from_year)s)
      AND (%(to_year)s::int IS NULL OR COALESCE(birth, death) <= %(to_year)s)
      -- && means "the two rectangles touch", and it uses the index of the column geom.
      AND (%(west)s::float IS NULL
           OR street.geom && ST_MakeEnvelope(%(west)s, %(south)s, %(east)s, %(north)s, 4326))
    ORDER BY street.id
"""

STREET = """
    SELECT street.id, street.name, name_eu AS "nameEu", category, district.name AS district,
           honoree_id, place_id, match_method, confidence, verified
    FROM street
    LEFT JOIN district ON district.id = street.district_id
    WHERE street.id = %(id)s
"""

HONOREE = """
    SELECT id, wikidata_qid AS qid, name, gender, birth AS born, death AS died,
           occupations, bio, photo, sources
    FROM honoree WHERE id = %(id)s
"""

PLACE = "SELECT id, wikidata_qid AS qid, name, bio, photo, sources FROM place WHERE id = %(id)s"

STREETS_OF_HONOREE = "SELECT id, name FROM street WHERE honoree_id = %(id)s ORDER BY name"

# Women and men are counted only in the category "person", so saints are not included.
STATS_BY_DISTRICT = """
    SELECT district.id, district.name,
           count(street.id) AS streets,
           count(honoree_id) + count(place_id) AS "withStory",
           count(*) FILTER (WHERE category = 'person' AND gender = 'female') AS women,
           count(*) FILTER (WHERE category = 'person' AND gender = 'male') AS men
    FROM district
    LEFT JOIN street ON street.district_id = district.id
    LEFT JOIN honoree ON honoree.id = street.honoree_id
    GROUP BY district.id
    ORDER BY district.name
"""
