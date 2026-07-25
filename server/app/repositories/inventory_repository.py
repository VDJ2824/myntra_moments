from datetime import UTC, datetime


class InventoryRepository:
    def __init__(self, database):
        self.collection = database.inventory

    async def list_by_skus(self, skus: list[str]) -> list[dict]:
        cursor = self.collection.find({"sku": {"$in": skus}})
        return [item async for item in cursor]

    async def get_by_sku(self, sku: str) -> list[dict]:
        cursor = self.collection.find({"sku": sku})
        return [item async for item in cursor]

    async def upsert_record(self, record: dict) -> list[dict]:
        await self.collection.update_one(
            {"sku": record["sku"], "warehouse": record["warehouse"], "city": record["city"]},
            {"$set": {**record, "updatedAt": datetime.now(UTC)}},
            upsert=True,
        )
        return await self.get_by_sku(record["sku"])

    async def bulk_upsert(self, inventory_records: list[dict]) -> int:
        count = 0
        for record in inventory_records:
            await self.collection.update_one(
                {"sku": record["sku"], "warehouse": record["warehouse"], "city": record["city"]},
                {"$set": {**record, "updatedAt": record.get("updatedAt", datetime.now(UTC))}},
                upsert=True,
            )
            count += 1
        return count
