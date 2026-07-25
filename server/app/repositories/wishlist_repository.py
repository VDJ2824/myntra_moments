from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4


class WishlistRepository:
    def __init__(self, database):
        self.collection = database.wishlist

    async def list_by_user(self, user_id: str) -> list[dict]:
        cursor = self.collection.find({"userId": user_id}).sort("createdAt", -1)
        return [item async for item in cursor]

    async def find_item(self, user_id: str, product_id: str) -> dict | None:
        return await self.collection.find_one({"userId": user_id, "productId": product_id})

    async def create(self, user_id: str, product_id: str, price_when_wishlisted) -> dict:
        now = datetime.now(UTC)
        document = {
            "_id": str(uuid4()),
            "userId": user_id,
            "productId": product_id,
            "priceWhenWishlisted": price_when_wishlisted,
            "createdAt": now,
            "updatedAt": now,
        }
        await self.collection.insert_one(document)
        return document

    async def delete(self, user_id: str, product_id: str) -> None:
        await self.collection.delete_one({"userId": user_id, "productId": product_id})
