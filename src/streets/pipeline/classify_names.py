"""Pipeline, second script: find the category of each street name.

A simple rule solves the clear names ("Calle Río Arga" is a place). The AI answers the rest.
"""

import json
import re
from pathlib import Path

from ai_answers import read_answers, write_questions

DATA = Path(__file__).parent.parent / "data"
CATEGORIES = ["person", "saint", "place", "event", "other"]

STREET_TYPES = (
    "Acceso|Avenida|Bajada|Belena|Boulevard|Calle|Camino|Campus|Carretera|Colonia|Cuesta|"
    "Escaleras|Grupo|Parque|Pasadizo|Pasaje|Pasarela|Paseo|Plaza|Plazuela|Polígono|Portal|"
    "Puente|Rincón|Ronda|Travesía"
)
# "Calle de la Merced" -> "Merced". Capital letters stay: "Calle Los Arcos" -> "Los Arcos".
STREET_TYPE = re.compile(rf"^(?:{STREET_TYPES}) (?:(?:del|de|la|las|los|el|a) )*")

PLACE = re.compile("^(Cendea|Concejo|Monasterio|Monte|Pico|Río|Señorío|Valle) ")
# Wikidata uses the short name of these places: "Concejo de Elcano" -> "Elcano".
NOT_IN_WIKIDATA = re.compile("^(Cendea|Concejo|Monte|Señorío)( de)? ")

INSTRUCTIONS = """Each key is a name taken from the streets of Pamplona, with the streets that use it.
Answer with a JSON object: {"<key>": {"category": ..., "full_name": ...}}.
- category: person, saint, place, event or other (trades, objects, letters, ideas, groups, orders).
- full_name: the complete name of the person, saint, place or event, to search for it in
  Wikidata. Use null if there is nothing to look up or if you are not sure who or what it is.
Do not guess: null is a good answer."""


def clean_name(street_name):
    return STREET_TYPE.sub("", street_name)


def classify(streets, answers):
    """Return one record for each street, and the questions that the rule cannot solve."""
    classified, questions = [], {}
    for street in streets:
        name = clean_name(street["name"])
        record = {"id": street["id"], "street": street["name"], "name": name}
        if name in answers:  # an answer also corrects the rule when Wikidata uses another name
            record.update(answers[name], classified_by="ai")
        elif PLACE.match(name):
            full_name = NOT_IN_WIKIDATA.sub("", name)
            record.update(category="place", full_name=full_name, classified_by="rule")
        else:
            record.update(category=None, full_name=None, classified_by=None)
        if not PLACE.match(name):
            questions.setdefault(name, []).append(street["name"])
        classified.append(record)
    return classified, questions


if __name__ == "__main__":
    features = json.loads((DATA / "streets.geojson").read_text(encoding="utf-8"))["features"]
    streets = [{"id": feature["id"], "name": feature["properties"]["name"]} for feature in features]
    classified, questions = classify(streets, read_answers("classify"))
    write_questions("classify", INSTRUCTIONS, questions)
    lines = ",\n".join(json.dumps(record, ensure_ascii=False) for record in classified)
    (DATA / "classified.json").write_text("[\n" + lines + "\n]\n", encoding="utf-8")
    for category in [*CATEGORIES, None]:
        print(category, sum(record["category"] == category for record in classified))
