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

## 6. Environment variables
None are required. To change the default database password before the first start, copy `.env.example` to `.env` and edit it.
