"""Assistant service: semantic search over the biographies."""

import os

from fastapi import FastAPI
from qdrant_client import QdrantClient

app = FastAPI(title="Kalemoria - Assistant service")
qdrant = QdrantClient(url=os.environ["QDRANT_URL"], timeout=3, check_compatibility=False)


@app.get("/health")
def health():
    """Check that the service can reach Qdrant."""
    # If the call fails, FastAPI answers with a 500 error and the gateway reports "down".
    qdrant.get_collections()
    return {"status": "ok", "dataStore": "Qdrant"}
