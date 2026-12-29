"""Pipeline, first script: download the streets of Pamplona from OpenStreetMap.

The result is saved in data/, so the app never needs to repeat the download.
"""

import json
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

OVERPASS_URL = "https://overpass.private.coffee/api/interpreter"
STREETS_FILE = Path(__file__).parent.parent / "data" / "streets.geojson"

# 344401 is Pamplona in OpenStreetMap. Overpass adds 3600000000 to turn it into an area.
# The list of types leaves out bus lanes, bike lanes and motorways.
STREETS_QUERY = """
    [out:json][timeout:50];
    area(3600344401)->.city;
    way(area.city)[name][highway~"^(residential|living_street|pedestrian|primary|secondary|tertiary|unclassified|service|footway|steps|path|track)$"];
    out geom;
"""
SMALL_WORDS = {"de", "del", "la", "las", "los", "el"}


def ask_overpass(query):
    body = urllib.parse.urlencode({"data": query}).encode()
    request = urllib.request.Request(OVERPASS_URL, body, {"User-Agent": "street-names-import/1.0"})
    for attempt in range(20):
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                return json.load(response)["elements"]
        except urllib.error.HTTPError as error:
            # 429 and 504 mean that this free public server is busy.
            if error.code not in (429, 504):
                raise
            print("The server is busy, trying again in 15 seconds")
            time.sleep(15)
    raise RuntimeError("The server is still busy. Try again later.")


def to_line(way):
    return [[point["lon"], point["lat"]] for point in way["geometry"]]


def simplify(name):
    """Make "Avenida de Pamplona" and "Avenida Pamplona" equal: no accents, no small words."""
    letters = unicodedata.normalize("NFD", name.lower())
    without_accents = "".join(letter for letter in letters if not unicodedata.combining(letter))
    return " ".join(word for word in without_accents.split() if word not in SMALL_WORDS)


def group_streets(ways, known_ids):
    """Join all the pieces that have the same name into one street."""
    streets = {}
    for way in ways:
        name = way["tags"].get("name:es", way["tags"]["name"])
        street = streets.setdefault(simplify(name), {"names": [], "name_eu": None, "lines": []})
        street["names"].append(name)
        street["name_eu"] = street["name_eu"] or way["tags"].get("name:eu")
        street["lines"].append(to_line(way))

    # A street keeps its id in later downloads, because saved routes will point to it.
    ids = dict(known_ids)
    next_number = max((int(street_id[4:]) for street_id in ids.values()), default=0) + 1
    features = []
    for key, street in sorted(streets.items()):
        if key not in ids:
            ids[key] = f"pam-{next_number:04}"
            next_number += 1
        most_used_name = max(street["names"], key=street["names"].count)
        properties = {"name": most_used_name, "name_eu": street["name_eu"]}
        geometry = {"type": "MultiLineString", "coordinates": street["lines"]}
        features.append({"type": "Feature", "id": ids[key], "properties": properties, "geometry": geometry})
    return features


def read_known_ids():
    if not STREETS_FILE.exists():
        return {}
    features = json.loads(STREETS_FILE.read_text(encoding="utf-8"))["features"]
    return {simplify(feature["properties"]["name"]): feature["id"] for feature in features}


def save(features):
    # One street per line, so Git shows clearly what changed after a new download.
    lines = ",\n".join(json.dumps(feature, ensure_ascii=False) for feature in features)
    text = '{"type": "FeatureCollection", "features": [\n' + lines + "\n]}\n"
    STREETS_FILE.write_text(text, encoding="utf-8")
    print(f"Saved {len(features)} streets")


if __name__ == "__main__":
    save(group_streets(ask_overpass(STREETS_QUERY), read_known_ids()))
