from __future__ import annotations

from datetime import UTC, datetime


class ReviewSummaryRepository:
    def __init__(self, database):
        self.collection = database.review_summaries

    async def get_cache(self, product_id: str) -> dict | None:
        return await self.collection.find_one({"_id": product_id})

    async def upsert_cache(
        self,
        product_id: str,
        *,
        latest_review_timestamp,
        review_count: int,
        payload: dict,
    ) -> dict:
        document = {
            "_id": product_id,
            "latestReviewTimestamp": latest_review_timestamp,
            "reviewCount": review_count,
            "payload": payload,
            "updatedAt": datetime.now(UTC),
        }
        await self.collection.update_one({"_id": product_id}, {"$set": document}, upsert=True)
        return document

    async def delete_cache(self, product_id: str) -> None:
        await self.collection.delete_one({"_id": product_id})
