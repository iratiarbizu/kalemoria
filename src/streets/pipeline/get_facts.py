"""Pipeline, fourth script: get the facts of each honouree from Wikidata and Wikipedia.

Wikidata gives the data (dates, gender, occupations, photo) and Wikipedia the text for the bios.
"""

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from wikidata import ask_wikidata

DATA = Path(__file__).parent.parent / "data"
FACTS_FILE = DATA / "facts.json"
WIKIPEDIA_URL = "https://es.wikipedia.org/w/api.php"
ITEMS_PER_QUERY = 60
ARTICLES_PER_QUERY = 20  # the maximum that Wikipedia accepts
MAX_CHARACTERS = 900

FACTS_QUERY = """
SELECT ?item (SAMPLE(?es) AS ?label) (SAMPLE(?mul) AS ?label_mul) (SAMPLE(?en) AS ?label_en)
       (SAMPLE(?text) AS ?description)
       (SAMPLE(?genderName) AS ?gender) (MIN(YEAR(?birth)) AS ?born) (MIN(YEAR(?death)) AS ?died)
       (GROUP_CONCAT(DISTINCT ?occupation; separator="|") AS ?occupations)
       (SAMPLE(?article) AS ?wikipedia) WHERE {
  VALUES ?item { %s }
  OPTIONAL { ?item rdfs:label ?es. FILTER(LANG(?es) = "es") }
  OPTIONAL { ?item rdfs:label ?mul. FILTER(LANG(?mul) = "mul") }
  OPTIONAL { ?item rdfs:label ?en. FILTER(LANG(?en) = "en") }
  OPTIONAL { ?item schema:description ?text. FILTER(LANG(?text) = "es") }
  OPTIONAL { ?item wdt:P21/rdfs:label ?genderName. FILTER(LANG(?genderName) = "en") }
  OPTIONAL { ?item wdt:P569 ?birth }
  OPTIONAL { ?item wdt:P570 ?death }
  OPTIONAL { ?item wdt:P106/rdfs:label ?occupation. FILTER(LANG(?occupation) = "en") }
  OPTIONAL { ?article schema:about ?item; schema:isPartOf <https://es.wikipedia.org/> }
} GROUP BY ?item"""

PHOTOS_QUERY = """
SELECT ?item (SAMPLE(?image) AS ?photo) WHERE {
  VALUES ?item { %s }
  ?item wdt:P18 ?image
} GROUP BY ?item"""


def in_groups(items, size):
    return [items[start : start + size] for start in range(0, len(items), size)]


def to_year(text):
    return int(text) if text else None


def get_wikidata_facts(qids):
    facts = {}
    for row in ask_wikidata(FACTS_QUERY % " ".join(f"wd:{qid}" for qid in qids)):
        qid = row["item"].split("/")[-1]
        facts[qid] = {
            "name": row.get("label") or row.get("label_mul") or row.get("label_en"),
            "description": row.get("description"),
            "gender": row.get("gender"),
            "born": to_year(row.get("born")),
            "died": to_year(row.get("died")),
            "occupations": sorted(filter(None, row["occupations"].split("|"))),
            "wikipedia": row.get("wikipedia"),
        }
    return facts


def get_photos(qids):
    """Return the address of a photo in Wikimedia Commons for the entities that have one."""
    rows = ask_wikidata(PHOTOS_QUERY % " ".join(f"wd:{qid}" for qid in qids))
    return {
        row["item"].split("/")[-1]: row["photo"].replace("http://", "https://") for row in rows
    }


def ask_wikipedia(titles):
    """Return the introduction of each article: {title: text}."""
    options = {
        "action": "query", "format": "json", "formatversion": 2, "prop": "extracts",
        "exintro": 1, "explaintext": 1, "exlimit": "max", "titles": "|".join(titles),
    }  # fmt: skip
    url = f"{WIKIPEDIA_URL}?{urllib.parse.urlencode(options)}"
    request = urllib.request.Request(url, headers={"User-Agent": "street-names-import/1.0"})
    for attempt in range(8):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                pages = json.load(response)["query"]["pages"]
            # A page without "extract" did not fit in this answer: we ask for it again later.
            return {page["title"]: page["extract"] for page in pages if "extract" in page}
        except urllib.error.HTTPError as error:
            if error.code != 429:
                raise
            # Wikipedia says how many seconds we have to wait before the next request.
            time.sleep(int(error.headers.get("Retry-After", 10)) + 1)
    raise RuntimeError("Wikipedia is still busy. Try again later.")


def to_title(url):
    return urllib.parse.unquote(url.split("/wiki/")[1]).replace("_", " ")


def save(facts):
    lines = ",\n".join(f'"{qid}": {json.dumps(each, ensure_ascii=False)}' for qid, each in facts.items())
    FACTS_FILE.write_text("{\n" + lines + "\n}\n", encoding="utf-8")


if __name__ == "__main__":
    links = json.loads((DATA / "links.json").read_text(encoding="utf-8"))
    qids = sorted({link["qid"] for link in links.values() if link["qid"]})
    saved = json.loads(FACTS_FILE.read_text(encoding="utf-8")) if FACTS_FILE.exists() else {}
    facts = {qid: saved[qid] for qid in qids if qid in saved}
    for group in in_groups([qid for qid in qids if qid not in facts], ITEMS_PER_QUERY):
        facts.update(get_wikidata_facts(group))
        save(facts)
        print(f"Wikidata facts: {len(facts)} of {len(qids)}")

    # An entity without a photo is saved with null, so that we do not ask for it again.
    for group in in_groups([qid for qid in qids if "photo" not in facts[qid]], ITEMS_PER_QUERY):
        photos = get_photos(group)
        for qid in group:
            facts[qid]["photo"] = photos.get(qid)
        save(facts)
    print(f"Photos: {sum(bool(each['photo']) for each in facts.values())} of {len(facts)}")

    # Only the articles that we do not have yet, so no request is repeated.
    missing = {
        to_title(each["wikipedia"]): each
        for each in facts.values()
        if each["wikipedia"] and "wikipedia_text" not in each
    }
    while missing:
        texts = ask_wikipedia(list(missing)[:ARTICLES_PER_QUERY])
        if not texts:
            raise RuntimeError("Wikipedia did not send any text")
        for title, text in texts.items():
            missing.pop(title)["wikipedia_text"] = text[:MAX_CHARACTERS]
        save(facts)
        print(f"Wikipedia: {len(missing)} articles left")
