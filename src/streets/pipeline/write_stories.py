"""Pipeline, fifth script: join everything in data/stories.json, the file that the app loads.

It also writes the questions for the short bios, which the AI answers using only facts.json.
"""

import json
from pathlib import Path

from ai_answers import read_answers, write_questions

DATA = Path(__file__).parent.parent / "data"

INSTRUCTIONS = """Each key is an entity of Wikidata that gives its name to a street of Pamplona.
Answer with a JSON object: {"<key>": "<short bio in simple English>"}.
Write one to three sentences using only the entry with the same key in data/facts.json.
If the entry says very little, write very little. Never add facts from memory."""


def read(file_name):
    return json.loads((DATA / file_name).read_text(encoding="utf-8"))


def is_person(category):
    """People and saints go to one table. Places, events and groups go to the other."""
    return category in ("person", "saint")


def make_place(qid, facts, bio):
    sources = [{"name": "Wikidata", "url": f"https://www.wikidata.org/wiki/{qid}"}]
    if facts["wikipedia"]:
        sources.append({"name": "Wikipedia", "url": facts["wikipedia"]})
    return {
        "qid": qid,
        "name": facts["name"],
        "bio": bio,
        "photo": facts["photo"],
        "sources": sources,
    }


def make_honoree(qid, facts, bio):
    """A person has the same data as a place, plus gender, dates and occupations."""
    born, died = facts["born"], facts["died"]
    if born and died and born > died:
        born, died = None, None  # the data of Wikidata is wrong, so we show no dates
    return {
        **make_place(qid, facts, bio),
        "gender": facts["gender"],
        "born": born,
        "died": died,
        "occupations": facts["occupations"],
    }


def make_street(street, links):
    """The story of a street: its category and the id of the honouree or place, if we found it."""
    link = links.get(street["full_name"], {"qid": None, "match_method": None, "confidence": None})
    return {"id": street["id"], "category": street["category"], **link}


if __name__ == "__main__":
    streets, links, facts = read("classified.json"), read("links.json"), read("facts.json")
    bios = read_answers("bios")
    write_questions("bios", INSTRUCTIONS, {qid: each["name"] for qid, each in facts.items()})

    stories = [make_street(street, links) for street in streets]
    people = {story["qid"] for story in stories if is_person(story["category"])}
    honorees = [make_honoree(qid, facts[qid], bios.get(qid)) for qid in facts if qid in people]
    places = [make_place(qid, facts[qid], bios.get(qid)) for qid in facts if qid not in people]
    parts = [
        f'"{name}": [\n' + ",\n".join(json.dumps(each, ensure_ascii=False) for each in items) + "\n]"
        for name, items in [("honorees", honorees), ("places", places), ("streets", stories)]
    ]
    (DATA / "stories.json").write_text("{" + ",\n".join(parts) + "}\n", encoding="utf-8")
    linked = sum(bool(story["qid"]) for story in stories)
    print(f"{len(honorees)} honourees, {len(places)} places, {linked} of {len(stories)} streets with a story")
