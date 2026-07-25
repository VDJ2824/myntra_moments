from datetime import UTC, datetime
from uuid import uuid4


class ReviewRepository:
    def __init__(self, database):
        self.collection = database.reviews

    async def list_all_by_product(self, product_id: str) -> list[dict]:
        cursor = self.collection.find({"productId": product_id}).sort("createdAt", -1)
        return [item async for item in cursor]

    async def list_by_product(
        self, product_id: str, page: int, page_size: int
    ) -> tuple[list[dict], int]:
        skip = (page - 1) * page_size
        cursor = (
            self.collection.find({"productId": product_id})
            .sort("createdAt", -1)
            .skip(skip)
            .limit(page_size)
        )
        items = [item async for item in cursor]
        total = await self.collection.count_documents({"productId": product_id})
        return items, total

    async def find_by_id(self, review_id: str) -> dict | None:
        return await self.collection.find_one({"_id": review_id})

    async def find_by_product_and_user(self, product_id: str, user_id: str) -> dict | None:
        return await self.collection.find_one({"productId": product_id, "userId": user_id})

    async def create(self, review_document: dict) -> dict:
        document = {
            **review_document,
            "_id": review_document.get("id") or str(uuid4()),
            "createdAt": review_document.get("createdAt", datetime.now(UTC)),
            "updatedAt": review_document.get("updatedAt", datetime.now(UTC)),
        }
        await self.collection.insert_one(document)
        return document

    async def update(self, review_id: str, update_fields: dict) -> dict | None:
        if update_fields:
            update_fields["updatedAt"] = datetime.now(UTC)
            await self.collection.update_one({"_id": review_id}, {"$set": update_fields})
        return await self.find_by_id(review_id)

    async def delete(self, review_id: str) -> None:
        await self.collection.delete_one({"_id": review_id})

    async def calculate_rating_summary(self, product_id: str) -> tuple[float, int]:
        pipeline = [
            {"$match": {"productId": product_id}},
            {
                "$group": {
                    "_id": "$productId",
                    "averageRating": {"$avg": "$rating"},
                    "ratingCount": {"$sum": 1},
                }
            },
        ]
        cursor = await self.collection.aggregate(pipeline)
        result = [item async for item in cursor]
        if not result:
            return 0.0, 0
        summary = result[0]
        return round(float(summary["averageRating"]), 2), int(summary["ratingCount"])

    async def bulk_upsert(self, reviews: list[dict]) -> int:
        count = 0
        for review in reviews:
            review_document = {**review, "_id": review["id"]}
            await self.collection.update_one(
                {"_id": review["id"]},
                {"$set": review_document},
                upsert=True,
            )
            count += 1
        return count
