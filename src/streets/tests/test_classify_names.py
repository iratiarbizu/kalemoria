from classify_names import classify, clean_name


def test_the_type_of_street_is_removed():
    assert clean_name("Calle de la Merced") == "Merced"
    assert clean_name("Paseo Sarasate") == "Sarasate"
    assert clean_name("Calle Los Arcos") == "Los Arcos"  # the article belongs to the town


def test_the_rule_solves_clear_places_and_the_ai_gets_the_rest():
    streets = [{"id": "pam-1", "name": "Calle Río Arga"}, {"id": "pam-2", "name": "Paseo Sarasate"}]
    classified, questions = classify(streets, answers={})
    assert classified[0]["category"] == "place"
    assert questions == {"Sarasate": ["Paseo Sarasate"]}


def test_a_saved_answer_is_used():
    answers = {"Sarasate": {"category": "person", "full_name": "Pablo de Sarasate"}}
    classified, _ = classify([{"id": "pam-2", "name": "Paseo Sarasate"}], answers)
    assert classified[0]["full_name"] == "Pablo de Sarasate"
