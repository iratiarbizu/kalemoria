"""These tests use the real data, so they need the database (see README, "Tests")."""

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def get_streets(**filters):
    response = client.get("/streets", params=filters)
    assert response.status_code == 200
    return [feature["properties"] for feature in response.json()["features"]]


def test_without_filters_we_get_all_the_streets():
    assert len(get_streets()) == 734


def test_filters_can_be_combined():
    streets = get_streets(category="person", gender="female")
    assert streets
    assert all(s["category"] == "person" and s["gender"] == "female" for s in streets)


def test_category_can_be_repeated():
    categories = {street["category"] for street in get_streets(category=["person", "saint"])}
    assert categories == {"person", "saint"}


def test_era_keeps_the_people_who_were_alive():
    # Sarasate lived from 1844 to 1908.
    assert "Pablo Sarasate" in [s["namedAfter"] for s in get_streets(fromYear=1900, toYear=2000)]
    assert "Pablo Sarasate" not in [s["namedAfter"] for s in get_streets(fromYear=1909)]
    assert "Pablo Sarasate" not in [s["namedAfter"] for s in get_streets(toYear=1843)]


def test_bbox_keeps_only_the_streets_in_that_part_of_the_map():
    near_the_paseo = [s["name"] for s in get_streets(bbox="-1.648,42.815,-1.643,42.818")]
    assert "Paseo Sarasate" in near_the_paseo
    assert len(near_the_paseo) < 734


def test_wrong_filters_are_rejected():
    assert client.get("/streets", params={"bbox": "1,2,3"}).status_code == 422
    assert client.get("/streets", params={"category": "river"}).status_code == 422
    assert client.get("/streets", params={"fromYear": 99999999999}).status_code == 422


def test_street_with_its_honouree():
    street = client.get("/streets/pam-0583").json()
    assert street["name"] == "Paseo Sarasate"
    assert street["honoree"]["qid"] == "Q204503"
    assert street["honoree"]["sources"]
    assert street["honoree"]["photo"].startswith("https://commons.wikimedia.org/")
    assert street["place"] is None


def test_unknown_street_and_honouree():
    assert client.get("/streets/pam-9999").status_code == 404
    assert client.get("/honorees/1").status_code == 404


def test_honouree_with_their_streets():
    honoree = client.get("/honorees/204503").json()
    assert "Paseo Sarasate" in [street["name"] for street in honoree["streets"]]


def test_stats_count_every_street_once():
    districts = client.get("/stats").json()
    assert len(districts) == 14
    assert sum(district["streets"] for district in districts) == 734
