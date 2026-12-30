# Kalemoria: how to run it

## 1. Required software
Docker Desktop (or Docker Engine with Docker Compose). Nothing else: Python, Node.js and the databases run inside containers.

## 2. Start everything
From this folder (`src/`):

```
docker compose up --build
```

The first time takes a few minutes. Press Ctrl+C to stop.

## 3. Services

| Service | Technology | Data store | Access |
|---|---|---|---|
| web | TypeScript, Vite, MapLibre GL, Nginx | - | http://localhost:8080 |
| gateway | Node.js, Fastify | - | http://localhost:3000 |
| streets | Python, FastAPI | PostgreSQL + PostGIS | private |
| assistant | Python, FastAPI | Qdrant | private |
| community | Node.js, Express | MongoDB | private |

## 4. Dependencies
Docker installs them from each `requirements.txt` (Python) and `package.json` (Node.js).

## 5. Use the web client

Open http://localhost:8080. The first start needs some seconds to load the data. If there are no streets yet, reload the page.

| Address | Screen |
|---|---|
| http://localhost:8080/map | The map. Each colour is a category, and pale streets have no story yet. Click a street to read its story. |
| http://localhost:8080/street/pam-0583 | The same map with one street open, to share it |
| http://localhost:8080/stats | Women and men in the street names, by district |

The gender and era filters change only the streets of the category "Person".

The background of the map and the photos come from external websites (OpenFreeMap and Wikimedia Commons), so they need an internet connection. No key is needed. Without a connection the streets appear on a plain background.

## 6. Test the API

Open http://localhost:3000/docs. This page lists all the addresses of the API. To try one, open it, press "Try it out" and then "Execute".

These examples also work directly in the browser:

| Address | What it returns |
|---|---|
| http://localhost:3000/api/health | State of every service |
| http://localhost:3000/api/streets/pam-0583 | Paseo Sarasate, with its story and sources |
| http://localhost:3000/api/honorees/204503 | Pablo Sarasate, with all his streets |
| http://localhost:3000/api/streets?category=person&gender=female | Streets named after women |
| http://localhost:3000/api/streets?fromYear=1800&toYear=1900 | Honourees who were alive in the 19th century |
| http://localhost:3000/api/stats?groupBy=district | Women and men in each district |

`/api/streets` also accepts `bbox=west,south,east,north` to ask only for one part of the map. All the filters can be combined.

Each service has an OpenAPI 3.1 description. FastAPI writes it for `streets` and `assistant` (`/openapi.json`). For `gateway` and `community` it is the file `openapi.yaml`.

## 7. Data
Everything that the app needs is already in `streets/data/`, and the `streets` service copies it to PostgreSQL every time it starts. No download and no API key are needed.

People and saints are in the table `honoree`. Places, events and groups are in the table `place`.

To see the story of a street:

```
docker compose exec postgres psql -U kalemoria -c "SELECT street.name, honoree.name, birth, death, bio FROM street JOIN honoree ON honoree.id = honoree_id WHERE street.name = 'Paseo Sarasate'"
```

### How the data was made
Five scripts in `streets/pipeline/`, in this order:

| Script | What it does | Result in `streets/data/` |
|---|---|---|
| `get_streets.py` | Downloads the streets from OpenStreetMap | `streets.geojson` |
| `classify_names.py` | Decides if each name is a person, saint, place, event or other | `classified.json` |
| `link_wikidata.py` | Searches each name in Wikidata and gives points to the candidates | `wikidata_candidates.json`, `links.json` |
| `get_facts.py` | Gets dates, gender, occupations, photo and the Wikipedia introduction | `facts.json` |
| `write_stories.py` | Joins everything and adds the short bios | `stories.json` |

To run one of them again (optional; searches that are already saved are not repeated):

```
docker compose exec streets python pipeline/link_wikidata.py
docker compose restart streets
```

### Use of AI
An AI model (Claude) did three tasks: classify the names that a rule cannot solve, choose between doubtful Wikidata candidates, and write the short bios from `facts.json`. The app does not call the AI. The scripts write the questions to `streets/data/ai/*_questions.json`, Claude answered them once by hand, and the answers are saved in `*_answers.json`. New streets would need this manual step again.

### Limitations
- 487 of the 734 streets have a story. The others have a common name ("Calle Mayor"), or we did not find the right entity in Wikidata.
- No link has been checked by a person yet, so the column `verified` is false in all the streets.
- The era filter needs at least one date. 16 streets named after a person or saint have none, so they do not appear when it is used.
- A few entries of OpenStreetMap are not real streets.
- 70 of the 409 people and places have no photo in Wikidata.
- Streets can be opened only with a mouse or a touch screen, or with their address (`/street/...`), not with the keyboard.

### Sources
- Streets: © OpenStreetMap contributors, [ODbL](https://www.openstreetmap.org/copyright).
- Districts: Ayuntamiento de Pamplona / Iruñeko Udala, [URBA_Pol_Barrios](https://sig.pamplona.es/descargas/URBA_Pol_Barrios.zip), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). File dated February 2024.
- Background map: [OpenFreeMap](https://openfreemap.org), © [OpenMapTiles](https://www.openmaptiles.org/), data from OpenStreetMap.
- Photos: [Wikimedia Commons](https://commons.wikimedia.org). They are not copied to this repository. Each photo links to its page, with its author and licence.
- Facts: [Wikidata](https://www.wikidata.org), CC0.
- Text used for the bios: [Spanish Wikipedia](https://es.wikipedia.org), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Each honouree keeps the link to its article.

## 8. Tests

```
docker compose exec streets python -m pytest
docker compose exec gateway npm test
```

The services must be running, because the tests of the API use the real data.

## 9. Environment variables
None are required, and there are no API keys. To change the default database password before the first start, copy `.env.example` to `.env` and edit it.
