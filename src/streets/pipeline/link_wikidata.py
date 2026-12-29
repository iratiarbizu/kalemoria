"""Pipeline, third script: link each name to its entity in Wikidata.

We search every name, give points to the candidates and accept a clear winner.
The AI chooses in the doubtful cases, and it can also say that no candidate is right.
"""

import json
import re
from pathlib import Path

from ai_answers import read_answers, write_questions
from get_streets import simplify
from wikidata import ask_wikidata

DATA = Path(__file__).parent.parent / "data"
CANDIDATES_FILE = DATA / "wikidata_candidates.json"
NAMES_PER_QUERY = 15

ENOUGH_POINTS = 0.8
CLEAR_ADVANTAGE = 0.2

# Things that share the name of a town or a person, but do not give their name to a street.
IGNORED = re.compile(
    "apellido|nombre (masculino|femenino)|alcalde|desambiguación|centro educativo|escuela|"
    "estación|edificio sede|edificio protegido|edición|obra escrita|revista|cuadro|circunscripción|vértice geodésico|"
    "capital del municipio|localidad capital"
)

SEARCH_QUERY = """
SELECT ?name ?item WHERE {
  VALUES ?name { %s }
  SERVICE wikibase:mwapi {
    bd:serviceParam wikibase:api "EntitySearch"; wikibase:endpoint "www.wikidata.org".
    bd:serviceParam mwapi:search ?name; mwapi:language "es"; mwapi:limit "7".
    ?item wikibase:apiOutputItem mwapi:item.
  }
}"""

# Q5 is "human", P625 are the coordinates, Q4018 is Navarre. P131 means "is in".
# P19, P20 and P551 are the places of birth, death and residence.
DETAILS_QUERY = """
SELECT ?item ?label ?description ?human ?located ?navarre ?born ?died
       (GROUP_CONCAT(DISTINCT ?anyName; separator="|") AS ?names) WHERE {
  VALUES ?item { %s }
  OPTIONAL { ?item rdfs:label ?es. FILTER(LANG(?es) = "es") }
  OPTIONAL { ?item rdfs:label ?en. FILTER(LANG(?en) IN ("en", "mul")) }
  BIND(COALESCE(?es, ?en) AS ?label)
  OPTIONAL { ?item schema:description ?description. FILTER(LANG(?description) = "es") }
  OPTIONAL { ?item rdfs:label|skos:altLabel ?anyName. FILTER(LANG(?anyName) IN ("es", "eu", "en", "mul")) }
  OPTIONAL { ?item wdt:P569 ?birth }
  OPTIONAL { ?item wdt:P570 ?death }
  BIND(YEAR(?birth) AS ?born)
  BIND(YEAR(?death) AS ?died)
  BIND(EXISTS { ?item wdt:P31 wd:Q5 } AS ?human)
  BIND(EXISTS { ?item wdt:P625 ?point } AS ?located)
  BIND(EXISTS { ?item wdt:P131*|((wdt:P19|wdt:P20|wdt:P551)/wdt:P131*) wd:Q4018 } AS ?navarre)
} GROUP BY ?item ?label ?description ?human ?located ?navarre ?born ?died"""

INSTRUCTIONS = """Each question is a name used by streets of Pamplona, with its candidates in Wikidata.
Answer with a JSON object: {"<key>": {"qid": ..., "confidence": ...}}.
- qid: the candidate that gives its name to the street, or null if none is right.
- confidence: from 0 to 1.
Being from Navarre is a good sign, but not a proof. Do not guess: null is a good answer."""


def search_candidates(names):
    """Return {name: [candidate, ...]} with what Wikidata says about each candidate."""
    values = " ".join(json.dumps(name, ensure_ascii=False) for name in names)
    found = ask_wikidata(SEARCH_QUERY % values)
    candidates = {name: [] for name in names}
    if not found:
        return candidates
    qids = {row["item"].split("/")[-1] for row in found}
    details = {}
    for row in ask_wikidata(DETAILS_QUERY % " ".join(f"wd:{qid}" for qid in sorted(qids))):
        qid = row["item"].split("/")[-1]
        details[qid] = {
            "qid": qid,
            "label": row.get("label", ""),
            "description": row.get("description", ""),
            "born": row.get("born"),
            "died": row.get("died"),
            "names": row["names"].split("|"),
            "human": row["human"] == "true",
            "located": row["located"] == "true",
            "navarre": row["navarre"] == "true",
        }
    for row in found:
        candidate = details.get(row["item"].split("/")[-1])
        if candidate and candidate not in candidates[row["name"]]:
            candidates[row["name"]].append(candidate)
    return candidates


def score(candidate, name, category):
    """Give points to a candidate, from 0 to 1."""
    points = 0
    if simplify(name) in [simplify(other) for other in candidate["names"]]:
        points += 0.5
    if (category == "person" and candidate["human"]) or (category == "place" and candidate["located"]):
        points += 0.2
    if candidate["navarre"] or re.search("navarr|pamplon", candidate["description"].lower()):
        points += 0.3
    return round(points, 2)


def choose(name, category, candidates):
    """Return (best candidate or None, points, is the winner clear?)."""
    useful = [each for each in candidates if each["label"] and not IGNORED.search(each["description"])]
    ranking = sorted(useful, key=lambda each: score(each, name, category), reverse=True)
    if not ranking:
        return None, 0, True
    points = [score(candidate, name, category) for candidate in ranking] + [0]
    is_clear = points[0] >= ENOUGH_POINTS and points[0] - points[1] >= CLEAR_ADVANTAGE
    return ranking[0], points[0], is_clear


def link(name, category, candidates, answer):
    """Return the link of a name: the Wikidata id, how we found it and how sure we are."""
    best, points, is_clear = choose(name, category, candidates)
    if best and is_clear:
        return {"qid": best["qid"], "match_method": "wikidata_score", "confidence": points}
    if answer and answer["qid"]:
        return {"qid": answer["qid"], "match_method": "ai", "confidence": answer["confidence"]}
    return {"qid": None, "match_method": "not_found", "confidence": 0}


def find_missing_candidates(names):
    """Search only the names that are not in the saved file, so no search is repeated."""
    text = CANDIDATES_FILE.read_text(encoding="utf-8") if CANDIDATES_FILE.exists() else "{}"
    saved = json.loads(text)
    missing = [name for name in names if name not in saved]
    for start in range(0, len(missing), NAMES_PER_QUERY):
        saved.update(search_candidates(missing[start : start + NAMES_PER_QUERY]))
        lines = ",\n".join(
            f"{json.dumps(name, ensure_ascii=False)}: {json.dumps(found, ensure_ascii=False)}"
            for name, found in saved.items()
        )
        CANDIDATES_FILE.write_text("{\n" + lines + "\n}\n", encoding="utf-8")
        print(f"Searched {start + len(missing[start : start + NAMES_PER_QUERY])} of {len(missing)} names")
    return saved


def describe(candidate):
    """The part of a candidate that the AI needs to choose."""
    years = f"{candidate['born'] or '?'}-{candidate['died'] or '?'}" if candidate["human"] else ""
    return " | ".join([candidate["label"], candidate["description"], years]).strip(" |")


if __name__ == "__main__":
    streets = json.loads((DATA / "classified.json").read_text(encoding="utf-8"))
    names = {street["full_name"]: street for street in streets if street["full_name"]}
    candidates = find_missing_candidates(list(names))
    answers = read_answers("link")

    links, questions = {}, {}
    for name, street in names.items():
        category = street["category"]
        links[name] = link(name, category, candidates[name], answers.get(name))
        if not choose(name, category, candidates[name])[2]:
            questions[name] = {
                "category": category,
                "streets": [each["street"] for each in streets if each["full_name"] == name],
                "candidates": {each["qid"]: describe(each) for each in candidates[name] if each["label"]},
            }
    write_questions("link", INSTRUCTIONS, questions)
    lines = ",\n".join(
        f"{json.dumps(name, ensure_ascii=False)}: {json.dumps(each)}" for name, each in links.items()
    )
    (DATA / "links.json").write_text("{\n" + lines + "\n}\n", encoding="utf-8")
    for method in ["wikidata_score", "ai", "not_found"]:
        print(method, sum(each["match_method"] == method for each in links.values()))
