class OccasionRepository:
    def __init__(self, database):
        self.collection = database.occasions

    async def list_active(self) -> list[dict]:
        cursor = self.collection.find({"isActive": True}).sort("name", 1)
        return [item async for item in cursor]

    async def list_all(self) -> list[dict]:
        cursor = self.collection.find({}).sort("name", 1)
        return [item async for item in cursor]

    async def get_by_id(self, occasion_id: str) -> dict | None:
        return await self.collection.find_one({"_id": occasion_id})

    async def get_by_slug(self, slug: str) -> dict | None:
        return await self.collection.find_one({"slug": slug})

    async def update(self, occasion_id: str, fields: dict) -> dict | None:
        await self.collection.update_one({"_id": occasion_id}, {"$set": fields})
        return await self.get_by_id(occasion_id)

    async def bulk_upsert(self, occasions: list[dict]) -> int:
        count = 0
        for occasion in occasions:
            occasion_document = {**occasion, "_id": occasion["id"]}
            await self.collection.update_one(
                {"_id": occasion["id"]},
                {"$set": occasion_document},
                upsert=True,
            )
            count += 1
        return count
