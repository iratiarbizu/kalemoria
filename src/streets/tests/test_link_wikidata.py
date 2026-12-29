from link_wikidata import link, score


def candidate(qid, name, human=True, navarre=False, description=""):
    return {
        "qid": qid, "label": name, "names": [name], "description": description,
        "human": human, "located": not human, "navarre": navarre,
    }  # fmt: skip


SARASATE = candidate("Q204503", "Pablo de Sarasate", navarre=True)


def test_score():
    assert score(SARASATE, "Pablo de Sarasate", "person") == 1
    assert score(candidate("Q1", "Pablo de Sarasate"), "Pablo de Sarasate", "person") == 0.7
    assert score(candidate("Q2", "Another name"), "Pablo de Sarasate", "person") == 0.2


def test_a_clear_winner_does_not_need_the_ai():
    result = link("Pablo de Sarasate", "person", [candidate("Q1", "Pablo"), SARASATE], answer=None)
    assert result == {"qid": "Q204503", "match_method": "wikidata_score", "confidence": 1}


def test_two_equal_candidates_need_the_ai():
    twins = [SARASATE, candidate("Q3", "Pablo de Sarasate", navarre=True)]
    assert link("Pablo de Sarasate", "person", twins, answer=None)["match_method"] == "not_found"
    answer = {"qid": "Q3", "confidence": 0.9}
    assert link("Pablo de Sarasate", "person", twins, answer)["qid"] == "Q3"


def test_a_school_with_the_same_name_is_ignored():
    school = candidate("Q4", "Pablo de Sarasate", human=False, navarre=True, description="centro educativo")
    assert link("Pablo de Sarasate", "person", [school], answer=None)["qid"] is None
