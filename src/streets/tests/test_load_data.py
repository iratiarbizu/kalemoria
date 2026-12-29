from load_data import read_districts


def test_the_official_file_has_the_14_districts():
    names = [name for _, name, _ in read_districts()]
    assert len(names) == 14
    assert "Azpilagaña" in names  # the letter ñ is read correctly
