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
| web | TypeScript, Vite, Nginx | - | http://localhost:8080 |
| gateway | Node.js, Fastify | - | http://localhost:3000 |
| streets | Python, FastAPI | PostgreSQL + PostGIS | private |
| assistant | Python, FastAPI | Qdrant | private |
| community | Node.js, Express | MongoDB | private |

## 4. Dependencies
Docker installs them from each `requirements.txt` (Python) and `package.json` (Node.js).

## 5. Test the API

```
curl http://localhost:3000/api/health
```

## 6. Street data
The streets and districts of Pamplona are already in `streets/data/`, and the `streets` service copies them to PostgreSQL every time it starts. No download is needed.

To see how many streets each district has:

```
docker compose exec postgres psql -U kalemoria -c "SELECT district.name, count(*) FROM street JOIN district ON district.id = street.district_id GROUP BY district.name ORDER BY count(*) DESC"
```

Optional: to download the streets again from OpenStreetMap (it can take a few minutes, because the public server is often busy):

```
docker compose exec streets python pipeline/step1_get_streets.py
docker compose restart streets
```

Sources:
- Streets: © OpenStreetMap contributors, [ODbL](https://www.openstreetmap.org/copyright).
- Districts: Ayuntamiento de Pamplona / Iruñeko Udala, [URBA_Pol_Barrios](https://sig.pamplona.es/descargas/URBA_Pol_Barrios.zip), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). File dated February 2024.

## 7. Tests

```
docker compose exec streets python -m pytest
```

## 8. Environment variables
None are required. To change the default database password before the first start, copy `.env.example` to `.env` and edit it.
