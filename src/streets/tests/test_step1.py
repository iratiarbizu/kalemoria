from pipeline.step1_get_streets import group_streets


def way(name, lon):
    return {"tags": {"name": name}, "geometry": [{"lon": lon, "lat": 42.8}, {"lon": lon + 1, "lat": 42.8}]}


def test_pieces_with_the_same_name_become_one_street():
    streets = group_streets([way("Paseo de Sarasate", 1), way("Paseo de Sarasate", 2)], {})
    assert len(streets) == 1
    assert len(streets[0]["geometry"]["coordinates"]) == 2


def test_a_street_keeps_its_id_in_a_new_download():
    streets = group_streets([way("Calle A", 1), way("Calle B", 2)], {"calle b": "pam-0007"})
    assert [street["id"] for street in streets] == ["pam-0008", "pam-0007"]


def test_two_spellings_of_a_name_are_the_same_street():
    ways = [way("Avenida Pamplona", 1), way("Avenida de Pamplona", 2), way("Avenida de Pamplona", 3)]
    streets = group_streets(ways, {})
    assert [street["properties"]["name"] for street in streets] == ["Avenida de Pamplona"]
