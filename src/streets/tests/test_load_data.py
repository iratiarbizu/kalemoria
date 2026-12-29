from load_data import read_districts, read_honorees, read_places, read_streets


def test_the_official_file_has_the_14_districts():
    names = [name for _, name, _ in read_districts()]
    assert len(names) == 14
    assert "Azpilagaña" in names  # the letter ñ is read correctly


def test_a_street_never_has_a_honouree_and_a_place():
    people = {honoree[0] for honoree in read_honorees()}
    places = {place[0] for place in read_places()}
    assert not people & places
    for street in read_streets():
        honoree_id, place_id = street[5], street[6]
        assert honoree_id is None or place_id is None
        assert honoree_id is None or honoree_id in people
        assert place_id is None or place_id in places
