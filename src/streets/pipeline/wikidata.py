"""Send queries to the public SPARQL service of Wikidata."""

import json
import time
import urllib.error
import urllib.parse
import urllib.request

WIKIDATA_URL = "https://query.wikidata.org/sparql"


def ask_wikidata(query):
    """Return the results as a list of simple dictionaries: {variable: text}."""
    body = urllib.parse.urlencode({"query": query, "format": "json"}).encode()
    request = urllib.request.Request(WIKIDATA_URL, body, {"User-Agent": "street-names-import/1.0"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                rows = json.load(response)["results"]["bindings"]
            time.sleep(1)  # the service is free and shared: we do not send queries all at once
            return [{name: cell["value"] for name, cell in row.items()} for row in rows]
        except urllib.error.HTTPError as error:
            # 429 means "too many requests" and 5xx that the service is busy.
            if error.code != 429 and error.code < 500:
                raise
            print("Wikidata is busy, waiting")
            time.sleep(int(error.headers.get("Retry-After", 20)))
    raise RuntimeError("Wikidata is still busy. Try again later.")
