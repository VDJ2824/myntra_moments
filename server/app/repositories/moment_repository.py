from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from fastapi.encoders import jsonable_encoder


class MomentRepository:
    def __init__(self, database):
        self.collection = database.moments

    async def list_by_user(self, user_id: str) -> list[dict]:
        cursor = self.collection.find({"userId": user_id}).sort("createdAt", -1)
        return [item async for item in cursor]

    async def find_by_id_for_user(self, moment_id: str, user_id: str) -> dict | None:
        return await self.collection.find_one({"_id": moment_id, "userId": user_id})

    async def create(self, document: dict) -> dict:
        stored = jsonable_encoder(
            {
                **document,
                "_id": document.get("id") or str(uuid4()),
                "createdAt": document.get("createdAt", datetime.now(UTC)),
                "updatedAt": document.get("updatedAt", datetime.now(UTC)),
            }
        )
        await self.collection.insert_one(stored)
        return stored

    async def update_name(self, moment_id: str, user_id: str, name: str) -> dict | None:
        await self.collection.update_one(
            {"_id": moment_id, "userId": user_id},
            {"$set": {"name": name, "updatedAt": datetime.now(UTC)}},
        )
        return await self.find_by_id_for_user(moment_id, user_id)

    async def delete(self, moment_id: str, user_id: str) -> None:
        await self.collection.delete_one({"_id": moment_id, "userId": user_id})

    async def latest_for_user(self, user_id: str) -> dict | None:
        cursor = self.collection.find({"userId": user_id}).sort("createdAt", -1).limit(1)
        items = [item async for item in cursor]
        return items[0] if items else None
