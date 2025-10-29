# app/database.py
from pymongo import MongoClient
from fastapi import Request
from functools import lru_cache
import os

# Default Mongo URI (from .env or fallback)
DEFAULT_MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DEFAULT_DB_NAME = os.getenv("MONGO_DB", "sharkbrowser")

@lru_cache(maxsize=10)
def get_mongo_client(uri: str):
    """Cache and reuse MongoClient connections."""
    return MongoClient(uri)

def get_user_db(request: Request):
    """
    Returns a MongoDB database object.
    - Tries to use X-User-DB-URI header if provided.
    - Falls back to default MONGO_URI in .env.
    """
    uri = request.headers.get("X-User-DB-URI", DEFAULT_MONGO_URI)
    db_name = request.headers.get("X-User-DB-NAME", DEFAULT_DB_NAME)

    client = get_mongo_client(uri)
    return client[db_name]
