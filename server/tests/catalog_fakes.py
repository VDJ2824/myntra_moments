from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime

from app.schemas.product import ProductListParams


class InMemoryProductRepository:
    def __init__(self, products: list[dict]):
        self.products = {product["id"]: deepcopy(product) for product in products}

    async def list_products(self, params: ProductListParams):
        items = [
            deepcopy(product) for product in self.products.values() if product.get("isActive", True)
        ]

        def contains(container: list[str], value: str | None) -> bool:
            return value is None or value in container

        filtered = []
        for product in items:
            search_blob = " ".join(
                [
                    product["name"],
                    product["brand"],
                    product["description"],
                    " ".join(product.get("tags", [])),
                ]
            ).lower()
            if params.search and params.search.lower() not in search_blob:
                continue
            if params.occasion and params.occasion not in product.get("occasions", []):
                continue
            if params.category and params.category != product.get("category"):
                continue
            if params.accessoryCategory and params.accessoryCategory != product.get("subcategory"):
                continue
            if params.colour and not contains(product.get("colours", []), params.colour):
                continue
            if params.brand and params.brand != product.get("brand"):
                continue
            if params.style and params.style not in product.get("styles", []):
                continue
            if params.minPrice is not None and product.get("discountedPrice", 0) < params.minPrice:
                continue
            if params.maxPrice is not None and product.get("discountedPrice", 0) > params.maxPrice:
                continue
            if params.minRating is not None and product.get("averageRating", 0) < params.minRating:
                continue
            if params.colourFamily and not any(
                variant.get("colourFamily") == params.colourFamily
                for variant in product.get("variants", [])
            ):
                continue
            if params.size and not any(
                variant.get("size") == params.size for variant in product.get("variants", [])
            ):
                continue
            filtered.append(product)

        if params.sort == "price_asc":
            filtered.sort(
                key=lambda product: (product["discountedPrice"], product["createdAt"]),
                reverse=False,
            )
        elif params.sort == "price_desc":
            filtered.sort(
                key=lambda product: (product["discountedPrice"], product["createdAt"]), reverse=True
            )
        elif params.sort == "rating_desc":
            filtered.sort(
                key=lambda product: (
                    product.get("averageRating", 0),
                    product.get("ratingCount", 0),
                ),
                reverse=True,
            )
        else:
            filtered.sort(
                key=lambda product: (product["createdAt"], product["updatedAt"]), reverse=True
            )

        total = len(filtered)
        start = (params.page - 1) * params.pageSize
        end = start + params.pageSize
        page_items = []
        for product in filtered[start:end]:
            product_copy = deepcopy(product)
            product_copy["_id"] = product_copy["id"]
            page_items.append(product_copy)
        return page_items, total

    async def list_all(self, *, active_only: bool = False):
        items = [deepcopy(product) for product in self.products.values()]
        if active_only:
            items = [product for product in items if product.get("isActive", True)]
        for item in items:
            item["_id"] = item["id"]
        return sorted(items, key=lambda product: product["createdAt"], reverse=True)

    async def get_by_slug(self, slug: str):
        for product in self.products.values():
            if product["slug"] == slug and product.get("isActive", True):
                item = deepcopy(product)
                item["_id"] = item["id"]
                return item
        return None

    async def get_by_id(self, product_id: str):
        product = self.products.get(product_id)
        if not product:
            return None
        item = deepcopy(product)
        item["_id"] = item["id"]
        return item

    async def create(self, product_document: dict):
        self.products[product_document["id"]] = deepcopy(product_document)
        return await self.get_by_id(product_document["id"])

    async def update(self, product_id: str, fields: dict):
        if product_id not in self.products:
            return None
        self.products[product_id].update(deepcopy(fields))
        self.products[product_id]["updatedAt"] = datetime.now(UTC)
        return await self.get_by_id(product_id)

    async def replace_images(self, product_id: str, images: list[dict]):
        return await self.update(product_id, {"images": deepcopy(images)})

    async def replace_variants(self, product_id: str, variants: list[dict]):
        return await self.update(product_id, {"variants": deepcopy(variants)})

    async def update_rating_summary(
        self, product_id: str, average_rating: float, rating_count: int
    ):
        if product_id in self.products:
            self.products[product_id]["averageRating"] = average_rating
            self.products[product_id]["ratingCount"] = rating_count


class InMemoryInventoryRepository:
    def __init__(self, inventory: list[dict]):
        self.inventory = [
            {**deepcopy(record), "updatedAt": record.get("updatedAt", datetime.now(UTC))}
            for record in inventory
        ]

    async def list_by_skus(self, skus: list[str]):
        return [deepcopy(record) for record in self.inventory if record["sku"] in skus]

    async def get_by_sku(self, sku: str):
        return [deepcopy(record) for record in self.inventory if record["sku"] == sku]

    async def upsert_record(self, record: dict):
        for index, existing in enumerate(self.inventory):
            if (
                existing["sku"] == record["sku"]
                and existing["warehouse"] == record["warehouse"]
                and existing["city"] == record["city"]
            ):
                self.inventory[index] = {
                    **existing,
                    **deepcopy(record),
                    "updatedAt": datetime.now(UTC),
                }
                return await self.get_by_sku(record["sku"])
        self.inventory.append({**deepcopy(record), "updatedAt": datetime.now(UTC)})
        return await self.get_by_sku(record["sku"])


class InMemoryReviewRepository:
    def __init__(self, reviews: list[dict]):
        self.reviews = {review["id"]: deepcopy(review) for review in reviews}
        self.sequence = len(self.reviews)

    async def list_by_product(self, product_id: str, page: int, page_size: int):
        items = [
            deepcopy(review)
            for review in self.reviews.values()
            if review["productId"] == product_id
        ]
        items.sort(key=lambda review: review["createdAt"], reverse=True)
        total = len(items)
        start = (page - 1) * page_size
        selected = items[start : start + page_size]
        for item in selected:
            item["_id"] = item["id"]
        return selected, total

    async def find_by_id(self, review_id: str):
        review = self.reviews.get(review_id)
        if not review:
            return None
        item = deepcopy(review)
        item["_id"] = item["id"]
        return item

    async def find_by_product_and_user(self, product_id: str, user_id: str):
        for review in self.reviews.values():
            if review["productId"] == product_id and review["userId"] == user_id:
                item = deepcopy(review)
                item["_id"] = item["id"]
                return item
        return None

    async def create(self, review_document: dict):
        self.sequence += 1
        review_id = review_document.get("id") or f"review-generated-{self.sequence}"
        created = deepcopy(review_document)
        timestamp = datetime.now(UTC).isoformat()
        created["id"] = review_id
        created.setdefault("createdAt", timestamp)
        created.setdefault("updatedAt", timestamp)
        self.reviews[review_id] = created
        created["_id"] = review_id
        return deepcopy(created)

    async def update(self, review_id: str, update_fields: dict):
        if review_id not in self.reviews:
            return None
        updated_fields = deepcopy(update_fields)
        updated_fields.setdefault("updatedAt", datetime.now(UTC).isoformat())
        self.reviews[review_id].update(updated_fields)
        updated = deepcopy(self.reviews[review_id])
        updated["_id"] = review_id
        return updated

    async def delete(self, review_id: str):
        self.reviews.pop(review_id, None)

    async def calculate_rating_summary(self, product_id: str):
        ratings = [
            review["rating"]
            for review in self.reviews.values()
            if review["productId"] == product_id
        ]
        if not ratings:
            return 0.0, 0
        return round(sum(ratings) / len(ratings), 2), len(ratings)


class InMemoryDeliveryRuleRepository:
    def __init__(self, rules: list[dict]):
        self.rules = {
            rule.get("id")
            or f"{rule['sourceCity'].lower()}-{rule['destinationCity'].lower()}": deepcopy(rule)
            for rule in rules
        }

    async def get_rule(self, source_city: str, destination_city: str):
        for rule in self.rules.values():
            if (
                rule["sourceCity"] == source_city
                and rule["destinationCity"] == destination_city
                and rule["isActive"]
            ):
                return deepcopy(rule)
        return None

    async def list_all(self):
        return [deepcopy(rule) for rule in self.rules.values()]

    async def upsert_rule(self, rule: dict):
        rule_id = (
            rule.get("id") or f"{rule['sourceCity'].lower()}-{rule['destinationCity'].lower()}"
        )
        self.rules[rule_id] = {**deepcopy(rule), "id": rule_id}
        return deepcopy(self.rules[rule_id])


class InMemoryOccasionRepository:
    def __init__(self, occasions: list[dict]):
        self.occasions = {
            occasion.get("id") or occasion.get("slug"): deepcopy(occasion) for occasion in occasions
        }

    async def list_active(self):
        return sorted(
            [
                deepcopy(occasion)
                for occasion in self.occasions.values()
                if occasion.get("isActive", True)
            ],
            key=lambda occasion: occasion["name"],
        )

    async def list_all(self):
        return sorted(
            [deepcopy(occasion) for occasion in self.occasions.values()],
            key=lambda occasion: occasion["name"],
        )

    async def get_by_id(self, occasion_id: str):
        occasion = self.occasions.get(occasion_id)
        if not occasion:
            return None
        return deepcopy(occasion)

    async def get_by_slug(self, slug: str):
        for occasion in self.occasions.values():
            if occasion.get("slug") == slug:
                return deepcopy(occasion)
        return None

    async def update(self, occasion_id: str, fields: dict):
        if occasion_id not in self.occasions:
            return None
        self.occasions[occasion_id].update(deepcopy(fields))
        return deepcopy(self.occasions[occasion_id])


class InMemoryHomepageRepository:
    def __init__(self, slides: list[dict]):
        self.slides = {slide["id"]: deepcopy(slide) for slide in slides}

    async def list_active_slides(self):
        return sorted(
            [deepcopy(slide) for slide in self.slides.values() if slide.get("isActive", True)],
            key=lambda slide: slide["order"],
        )

    async def list_all_slides(self):
        return sorted(
            [deepcopy(slide) for slide in self.slides.values()], key=lambda slide: slide["order"]
        )

    async def get_slide(self, slide_id: str):
        slide = self.slides.get(slide_id)
        return deepcopy(slide) if slide else None

    async def upsert_slide(self, slide: dict):
        self.slides[slide["id"]] = deepcopy(slide)
        return await self.get_slide(slide["id"])


class InMemoryMomentRepository:
    def __init__(self, moments: list[dict] | None = None):
        self.moments = [deepcopy(moment) for moment in (moments or [])]

    async def latest_for_user(self, user_id: str):
        user_moments = [
            deepcopy(moment) for moment in self.moments if moment.get("userId") == user_id
        ]
        user_moments.sort(
            key=lambda moment: moment.get("updatedAt") or moment.get("createdAt"),
            reverse=True,
        )
        active = [moment for moment in user_moments if moment.get("status", "active") == "active"]
        return deepcopy(active[0] if active else user_moments[0]) if user_moments else None


class InMemoryReviewSummaryRepository:
    def __init__(self):
        self.cache = {}

    async def get_cache(self, product_id: str):
        return self.cache.get(product_id)

    async def upsert_cache(self, product_id: str, **payload):
        self.cache[product_id] = {"_id": product_id, **payload}
        return self.cache[product_id]

    async def delete_cache(self, product_id: str) -> None:
        self.cache.pop(product_id, None)
