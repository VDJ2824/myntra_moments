class HomepageRepository:
    def __init__(self, database):
        self.collection = database.homepage_carousel

    async def list_active_slides(self) -> list[dict]:
        cursor = self.collection.find({"isActive": True}).sort("order", 1)
        return [item async for item in cursor]

    async def list_all_slides(self) -> list[dict]:
        cursor = self.collection.find({}).sort("order", 1)
        return [item async for item in cursor]

    async def get_slide(self, slide_id: str) -> dict | None:
        return await self.collection.find_one({"_id": slide_id})

    async def upsert_slide(self, slide: dict) -> dict:
        await self.collection.update_one(
            {"_id": slide["id"]},
            {"$set": {**slide, "_id": slide["id"]}},
            upsert=True,
        )
        return await self.get_slide(slide["id"])

    async def bulk_upsert(self, slides: list[dict]) -> int:
        count = 0
        for slide in slides:
            await self.upsert_slide(slide)
            count += 1
        return count
