from __future__ import annotations

from fastapi import HTTPException, status

from app.schemas.wishlist import WishlistEnvelope, WishlistItemPublic


class WishlistService:
    def __init__(self, wishlist_repository, product_repository):
        self.wishlist_repository = wishlist_repository
        self.product_repository = product_repository

    async def list_items(self, user_id: str) -> dict:
        items = await self.wishlist_repository.list_by_user(user_id)
        serialized = []
        for item in items:
            product = await self.product_repository.get_by_id(item["productId"])
            if not product:
                continue
            serialized.append(self._serialize_item(item, product))
        return WishlistEnvelope(items=serialized).model_dump(mode="json")

    async def add_item(self, user_id: str, product_id: str) -> dict:
        existing = await self.wishlist_repository.find_item(user_id, product_id)
        if existing:
            product = await self.product_repository.get_by_id(product_id)
            if not product:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Product not found.",
                )
            return {"item": self._serialize_item(existing, product)}

        product = await self.product_repository.get_by_id(product_id)
        if not product or not product.get("isActive", True):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

        created = await self.wishlist_repository.create(
            user_id,
            product_id,
            product["discountedPrice"],
        )
        return {"item": self._serialize_item(created, product)}

    async def remove_item(self, user_id: str, product_id: str) -> None:
        existing = await self.wishlist_repository.find_item(user_id, product_id)
        if not existing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Wishlist item not found.",
            )
        await self.wishlist_repository.delete(user_id, product_id)

    @staticmethod
    def _serialize_item(item: dict, product: dict) -> dict:
        active_variants = [
            variant for variant in product.get("variants", []) if variant.get("isActive", True)
        ]
        available_sizes = sorted(
            {variant.get("size") for variant in active_variants if variant.get("size")}
        )
        available_colours = sorted(
            {variant.get("colour") for variant in active_variants if variant.get("colour")}
        )
        payload = {
            "id": item.get("_id") or item.get("id"),
            "userId": item["userId"],
            "productId": product.get("_id") or product["id"],
            "productName": product["name"],
            "slug": product["slug"],
            "brand": product["brand"],
            "category": product["category"],
            "subcategory": product["subcategory"],
            "primaryImage": next(
                (image for image in product.get("images", []) if image.get("isPrimary")),
                product.get("images", [None])[0] if product.get("images") else None,
            ),
            "currentPrice": product["discountedPrice"],
            "priceWhenWishlisted": item["priceWhenWishlisted"],
            "isAvailable": bool(product.get("isActive", True) and active_variants),
            "availableSizes": available_sizes,
            "availableColours": available_colours,
            "occasions": product.get("occasions", []),
            "createdAt": item["createdAt"],
            "updatedAt": item["updatedAt"],
        }
        return WishlistItemPublic(**payload).model_dump(mode="json")
