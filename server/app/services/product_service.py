from fastapi import HTTPException, status

from app.schemas.product import (
    ProductDetailEnvelope,
    ProductListItem,
    ProductListParams,
    ProductPublic,
)
from app.utils.product_images import select_primary_product_image


class ProductService:
    def __init__(self, product_repository, inventory_service):
        self.product_repository = product_repository
        self.inventory_service = inventory_service

    @staticmethod
    def _primary_image(product: dict):
        return select_primary_product_image(product)

    @staticmethod
    def _serialize_product_list_item(product: dict) -> dict:
        payload = {
            "id": product.get("_id") or product["id"],
            "name": product["name"],
            "slug": product["slug"],
            "brand": product["brand"],
            "category": product["category"],
            "subcategory": product["subcategory"],
            "gender": product["gender"],
            "discountedPrice": product["discountedPrice"],
            "originalPrice": product["originalPrice"],
            "occasions": product.get("occasions", []),
            "styles": product.get("styles", []),
            "colours": product.get("colours", []),
            "averageRating": product.get("averageRating", 0),
            "ratingCount": product.get("ratingCount", 0),
            "primaryImage": ProductService._primary_image(product),
            "variants": product.get("variants", []),
            "isActive": product.get("isActive", True),
            "createdAt": product["createdAt"],
            "updatedAt": product["updatedAt"],
        }
        return ProductListItem(**payload).model_dump(mode="json")

    async def list_products(self, params: ProductListParams) -> dict:
        products, total = await self.product_repository.list_products(params)
        items = [self._serialize_product_list_item(product) for product in products]
        total_pages = max((total + params.pageSize - 1) // params.pageSize, 1)
        return {
            "products": items,
            "meta": {
                "page": params.page,
                "pageSize": params.pageSize,
                "total": total,
                "totalPages": total_pages,
                "hasNextPage": params.page < total_pages,
                "hasPreviousPage": params.page > 1,
            },
        }

    async def list_featured_products(self, limit: int = 8) -> list[dict]:
        products = await self.product_repository.list_all(active_only=True)
        ranked = sorted(
            products,
            key=lambda item: (
                item.get("averageRating", 0),
                item.get("ratingCount", 0),
                item["createdAt"],
            ),
            reverse=True,
        )
        return [self._serialize_product_list_item(product) for product in ranked[:limit]]

    async def list_all_products(self) -> list[dict]:
        products = await self.product_repository.list_all(active_only=False)
        return [await self._serialize_product_detail(product) for product in products]

    async def get_product_by_slug(self, slug: str) -> dict:
        product = await self.product_repository.get_by_slug(slug)
        if not product:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
        return ProductDetailEnvelope(
            product=ProductPublic(**(await self._detail_payload(product)))
        ).model_dump(mode="json")

    async def get_product_by_id(self, product_id: str) -> dict:
        product = await self.product_repository.get_by_id(product_id)
        if not product:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
        return ProductDetailEnvelope(
            product=ProductPublic(**(await self._detail_payload(product)))
        ).model_dump(mode="json")

    async def validate_product(self, product_id: str) -> dict:
        product = await self.product_repository.get_by_id(product_id)
        if not product or not product.get("isActive", True):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
        return product

    async def _detail_payload(self, product: dict) -> dict:
        skus = [variant["sku"] for variant in product.get("variants", [])]
        inventory_map = await self.inventory_service.map_inventory_by_sku(skus)
        payload = {
            **product,
            "id": product.get("_id") or product["id"],
            "inventory": [record for sku in skus for record in inventory_map.get(sku, [])],
        }
        payload.pop("_id", None)
        return payload

    async def _serialize_product_detail(self, product: dict) -> dict:
        return ProductPublic(**(await self._detail_payload(product))).model_dump(mode="json")
