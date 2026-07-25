import re
from datetime import UTC, datetime

from pymongo import ASCENDING, DESCENDING

from app.schemas.catalogue_values import (
    canonical_category,
    canonical_colour_family,
    canonical_occasion,
)
from app.schemas.product import ProductListParams


class ProductRepository:
    def __init__(self, database):
        self.collection = database.products

    @staticmethod
    def build_filters(params: ProductListParams) -> dict:
        filters: dict = {"isActive": True}
        if params.search:
            pattern = re.escape(params.search)
            filters["$or"] = [
                {"name": {"$regex": pattern, "$options": "i"}},
                {"brand": {"$regex": pattern, "$options": "i"}},
                {"description": {"$regex": pattern, "$options": "i"}},
                {"tags": {"$regex": pattern, "$options": "i"}},
            ]
        if params.occasion:
            normalized_occasion = canonical_occasion(params.occasion)
            occasion_filter = {
                "$or": [
                    {"occasions": {"$in": [params.occasion, normalized_occasion]}},
                    {"occasionSlugs": normalized_occasion},
                ]
            }
            if "$or" in filters:
                filters["$and"] = [{"$or": filters.pop("$or")}, occasion_filter]
            else:
                filters.update(occasion_filter)
        if params.category:
            filters["category"] = {"$in": [params.category, canonical_category(params.category)]}
        if params.accessoryCategory:
            filters["subcategory"] = {
                "$in": [params.accessoryCategory, canonical_category(params.accessoryCategory)]
            }
        if params.colour:
            filters["colours"] = params.colour
        if params.colourFamily:
            filters["variants.colourFamily"] = {
                "$in": [params.colourFamily, canonical_colour_family(params.colourFamily)]
            }
        if params.size:
            filters["variants.size"] = params.size
        if params.brand:
            filters["brand"] = params.brand
        if params.style:
            filters["styles"] = params.style
        if params.minRating is not None:
            filters["averageRating"] = {"$gte": params.minRating}
        if params.minPrice is not None or params.maxPrice is not None:
            filters["discountedPrice"] = {}
            if params.minPrice is not None:
                filters["discountedPrice"]["$gte"] = params.minPrice
            if params.maxPrice is not None:
                filters["discountedPrice"]["$lte"] = params.maxPrice
        return filters

    @staticmethod
    def build_sort(sort: str):
        mapping = {
            "price_asc": [("discountedPrice", ASCENDING), ("createdAt", DESCENDING)],
            "price_desc": [("discountedPrice", DESCENDING), ("createdAt", DESCENDING)],
            "rating_desc": [("averageRating", DESCENDING), ("ratingCount", DESCENDING)],
            "newest": [("createdAt", DESCENDING), ("updatedAt", DESCENDING)],
        }
        return mapping[sort]

    async def list_products(self, params: ProductListParams) -> tuple[list[dict], int]:
        filters = self.build_filters(params)
        skip = (params.page - 1) * params.pageSize
        cursor = (
            self.collection.find(filters)
            .sort(self.build_sort(params.sort))
            .skip(skip)
            .limit(params.pageSize)
        )
        items = [item async for item in cursor]
        total = await self.collection.count_documents(filters)
        return items, total

    async def list_all(self, *, active_only: bool = False) -> list[dict]:
        query = {"isActive": True} if active_only else {}
        cursor = self.collection.find(query).sort("createdAt", -1)
        return [item async for item in cursor]

    async def get_by_slug(self, slug: str) -> dict | None:
        return await self.collection.find_one({"slug": slug, "isActive": True})

    async def get_by_id(self, product_id: str) -> dict | None:
        return await self.collection.find_one({"_id": product_id})

    async def create(self, product_document: dict) -> dict:
        await self.collection.insert_one({**product_document, "_id": product_document["id"]})
        return await self.get_by_id(product_document["id"])

    async def update(self, product_id: str, fields: dict) -> dict | None:
        payload = {**fields, "updatedAt": datetime.now(UTC)}
        await self.collection.update_one({"_id": product_id}, {"$set": payload})
        return await self.get_by_id(product_id)

    async def replace_images(self, product_id: str, images: list[dict]) -> dict | None:
        return await self.update(product_id, {"images": images})

    async def replace_variants(self, product_id: str, variants: list[dict]) -> dict | None:
        return await self.update(product_id, {"variants": variants})

    async def update_rating_summary(
        self, product_id: str, average_rating: float, rating_count: int
    ) -> None:
        await self.collection.update_one(
            {"_id": product_id},
            {
                "$set": {
                    "averageRating": average_rating,
                    "ratingCount": rating_count,
                    "updatedAt": datetime.now(UTC),
                }
            },
        )

    async def bulk_upsert(self, products: list[dict]) -> int:
        count = 0
        for product in products:
            product_document = {**product, "_id": product["id"]}
            await self.collection.update_one(
                {"_id": product["id"]},
                {"$set": product_document},
                upsert=True,
            )
            count += 1
        return count
