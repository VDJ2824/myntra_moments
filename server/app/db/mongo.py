from fastapi import FastAPI
from pymongo import AsyncMongoClient

from app.core.config import get_settings

settings = get_settings()


async def connect_to_mongo(app: FastAPI) -> None:
    if getattr(app.state, "mongo_client", None) is None:
        client = AsyncMongoClient(settings.mongodb_uri)
        app.state.mongo_client = client
        app.state.mongo_db = client[settings.mongodb_db_name]


async def close_mongo_connection(app: FastAPI) -> None:
    client = getattr(app.state, "mongo_client", None)
    if client is not None:
        client.close()
        app.state.mongo_client = None
        app.state.mongo_db = None
