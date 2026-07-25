class DeliveryRuleRepository:
    def __init__(self, database):
        self.collection = database.delivery_rules

    async def get_rule(self, source_city: str, destination_city: str) -> dict | None:
        return await self.collection.find_one(
            {"sourceCity": source_city, "destinationCity": destination_city, "isActive": True}
        )

    async def list_all(self) -> list[dict]:
        cursor = self.collection.find({}).sort([("sourceCity", 1), ("destinationCity", 1)])
        return [item async for item in cursor]

    async def upsert_rule(self, rule: dict) -> dict:
        rule_id = (
            rule.get("id") or f"{rule['sourceCity'].lower()}-{rule['destinationCity'].lower()}"
        )
        await self.collection.update_one(
            {"_id": rule_id},
            {"$set": {**rule, "_id": rule_id, "id": rule_id}},
            upsert=True,
        )
        return await self.collection.find_one({"_id": rule_id})

    async def bulk_upsert(self, delivery_rules: list[dict]) -> int:
        count = 0
        for rule in delivery_rules:
            rule_document = {**rule, "_id": rule["id"]}
            await self.collection.update_one(
                {"_id": rule["id"]},
                {"$set": rule_document},
                upsert=True,
            )
            count += 1
        return count
