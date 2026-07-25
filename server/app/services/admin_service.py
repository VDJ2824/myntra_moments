from fastapi import HTTPException, status

from app.schemas.admin import ProductUpdateRequest
from app.schemas.delivery_rule import DeliveryRulePublic
from app.schemas.inventory import InventoryRecordPublic
from app.schemas.occasion import OccasionPublic
from app.schemas.product import ProductCreate


class AdminService:
    def __init__(
        self,
        product_repository,
        product_service,
        inventory_repository,
        delivery_rule_repository,
        occasion_repository,
        homepage_service,
        image_service,
    ):
        self.product_repository = product_repository
        self.product_service = product_service
        self.inventory_repository = inventory_repository
        self.delivery_rule_repository = delivery_rule_repository
        self.occasion_repository = occasion_repository
        self.homepage_service = homepage_service
        self.image_service = image_service

    async def list_products(self) -> list[dict]:
        return await self.product_service.list_all_products()

    async def create_product(self, payload: ProductCreate) -> dict:
        existing = await self.product_repository.get_by_id(payload.id)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="Product id already exists."
            )
        created = await self.product_repository.create(payload.model_dump(mode="python"))
        return await self.product_service._serialize_product_detail(created)

    async def update_product(self, product_id: str, payload: ProductUpdateRequest) -> dict:
        product = await self.product_repository.get_by_id(product_id)
        if not product:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
        updated = await self.product_repository.update(
            product_id, payload.model_dump(exclude_none=True)
        )
        return await self.product_service._serialize_product_detail(updated)

    async def replace_product_variants(self, product_id: str, variants: list[dict]) -> dict:
        product = await self.product_repository.replace_variants(product_id, variants)
        if not product:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
        return await self.product_service._serialize_product_detail(product)

    async def upload_product_image(self, product_id: str, file, alt: str, is_primary: bool) -> dict:
        product = await self.product_repository.get_by_id(product_id)
        if not product:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
        existing_primary = next(
            (image for image in product.get("images", []) if image.get("isPrimary") and is_primary),
            None,
        )
        image = await self.image_service.upload_image(
            file,
            folder="myntra-moments/products",
            alt=alt,
            existing_public_id=existing_primary.get("publicId") if existing_primary else None,
            is_primary=is_primary,
        )
        images = [
            entry
            for entry in product.get("images", [])
            if not (is_primary and entry.get("isPrimary"))
        ]
        if is_primary:
            images = [{**entry, "isPrimary": False} for entry in images]
        images.append(image)
        updated = await self.product_repository.replace_images(product_id, images)
        return await self.product_service._serialize_product_detail(updated)

    async def update_inventory(self, sku: str, record: dict) -> list[dict]:
        inventory = await self.inventory_repository.upsert_record({**record, "sku": sku})
        return [InventoryRecordPublic(**item).model_dump(mode="json") for item in inventory]

    async def list_delivery_rules(self) -> list[dict]:
        rules = await self.delivery_rule_repository.list_all()
        return [DeliveryRulePublic(**rule).model_dump(mode="json") for rule in rules]

    async def update_delivery_rule(self, payload: dict) -> dict:
        rule = await self.delivery_rule_repository.upsert_rule(payload)
        return DeliveryRulePublic(**rule).model_dump(mode="json")

    async def update_occasion(self, occasion_id: str, payload: dict) -> dict:
        occasion = await self.occasion_repository.update(occasion_id, payload)
        if not occasion:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Occasion not found.")
        return OccasionPublic(
            **{**occasion, "id": occasion.get("id") or occasion.get("_id")}
        ).model_dump(mode="json")

    async def upload_occasion_image(self, occasion_id: str, file, alt: str) -> dict:
        occasion = await self.occasion_repository.get_by_id(occasion_id)
        if not occasion:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Occasion not found.")
        image = await self.image_service.upload_image(
            file,
            folder="myntra-moments/occasions",
            alt=alt,
            is_primary=True,
        )
        updated = await self.occasion_repository.update(occasion_id, {"heroImage": image["url"]})
        return OccasionPublic(
            **{**updated, "id": updated.get("id") or updated.get("_id")}
        ).model_dump(mode="json")

    async def list_homepage_slides(self) -> list[dict]:
        return await self.homepage_service.list_carousel_slides()

    async def upsert_homepage_slide(self, payload: dict) -> dict:
        return await self.homepage_service.upsert_slide(payload)

    async def upload_homepage_slide_image(self, slide_id: str, file, alt: str) -> dict:
        slides = await self.homepage_service.list_carousel_slides()
        slide = next((item for item in slides if item["id"] == slide_id), None)
        if not slide:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Homepage slide not found."
            )
        image = await self.image_service.upload_image(
            file,
            folder="myntra-moments/homepage",
            alt=alt,
            existing_public_id=slide["image"].get("publicId"),
            is_primary=True,
        )
        payload = {**slide, "image": image}
        return await self.homepage_service.upsert_slide(payload)
