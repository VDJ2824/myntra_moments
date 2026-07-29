from __future__ import annotations

import json
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from app.api.dependencies.auth import get_current_user, get_user_repository
from app.api.dependencies.catalog import (
    get_admin_service,
    get_delivery_rule_repository,
    get_delivery_rule_service,
    get_delivery_service,
    get_homepage_repository,
    get_homepage_service,
    get_image_service,
    get_inventory_repository,
    get_inventory_service,
    get_occasion_repository,
    get_occasion_service,
    get_product_repository,
    get_product_service,
    get_review_service,
)
from app.api.dependencies.profile import get_profile_service
from app.main import app
from app.services.admin_service import AdminService
from app.services.delivery_rule_service import DeliveryRuleService
from app.services.delivery_service import DeliveryService
from app.services.homepage_service import HomepageService
from app.services.inventory_service import InventoryService
from app.services.occasion_service import OccasionService
from app.services.product_service import ProductService
from app.services.profile_service import ProfileService
from app.services.review_service import ReviewService
from app.services.user_service import UserService
from tests.catalog_fakes import (
    InMemoryDeliveryRuleRepository,
    InMemoryHomepageRepository,
    InMemoryInventoryRepository,
    InMemoryMomentRepository,
    InMemoryOccasionRepository,
    InMemoryProductRepository,
    InMemoryReviewRepository,
    InMemoryReviewSummaryRepository,
)

SEED_DIR = Path(__file__).resolve().parents[2] / "seed"


class FakeImageService:
    async def upload_image(
        self,
        file,
        *,
        folder: str,
        alt: str,
        public_id: str | None = None,
        existing_public_id: str | None = None,
        is_primary: bool = False,
    ):
        content = await file.read()
        await file.seek(0)
        if file.content_type not in {"image/jpeg", "image/png", "image/webp", "image/avif"}:
            from fastapi import HTTPException, status

            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid image MIME type."
            )
        if len(content) > 5 * 1024 * 1024:
            from fastapi import HTTPException, status

            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Image file is too large.",
            )
        safe_name = public_id or (file.filename or "upload").split(".")[0]
        public_id = f"{folder}/{safe_name}".replace(" ", "-").lower()
        return {
            "url": f"https://cdn.example.com/{public_id}.jpg",
            "publicId": public_id,
            "alt": alt,
            "isPrimary": is_primary,
            "width": 1200,
            "height": 1600,
            "format": "jpg",
            "optimizedUrls": {
                "thumbnail": f"https://cdn.example.com/{public_id}-thumb.jpg",
                "card": f"https://cdn.example.com/{public_id}-card.jpg",
                "hero": f"https://cdn.example.com/{public_id}-hero.jpg",
            },
        }

    def delete_image(self, public_id: str | None) -> None:
        return None


class FakeUserRepository:
    def __init__(self):
        self.users_by_id = {}
        self.users_by_email = {}
        self.users_by_name = {}
        self.sequence = 0

    async def find_by_email(self, email: str):
        return self.users_by_email.get(email.lower())

    async def find_by_name(self, name: str):
        return self.users_by_name.get(name.strip().lower())

    async def find_by_id(self, user_id: str):
        return self.users_by_id.get(user_id)

    async def create(self, user_document: dict):
        self.sequence += 1
        identifier = user_document.get("id") or str(self.sequence)
        created = {
            **user_document,
            "_id": identifier,
            "createdAt": user_document.get("createdAt", datetime.now(UTC)),
            "updatedAt": user_document.get("updatedAt", datetime.now(UTC)),
        }
        self.users_by_id[identifier] = created
        self.users_by_email[created["email"]] = created
        self.users_by_name[created["name"].strip().lower()] = created
        return created

    async def update_profile(self, user_id: str, fields: dict):
        existing = self.users_by_id[user_id]
        old_name = existing["name"].strip().lower()
        existing.update(fields)
        existing["updatedAt"] = datetime.now(UTC)
        self.users_by_email[existing["email"]] = existing
        if old_name in self.users_by_name and self.users_by_name[old_name] is existing:
            del self.users_by_name[old_name]
        self.users_by_name[existing["name"].strip().lower()] = existing
        return existing


@pytest.fixture()
def fake_repository():
    repository = FakeUserRepository()
    app.dependency_overrides[get_user_repository] = lambda: repository
    yield repository
    app.dependency_overrides.clear()


@pytest.fixture()
async def client(fake_repository):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as test_client:
        yield test_client


@pytest.fixture(scope="session")
def seed_payloads():
    payloads = {}
    for filename in [
        "products.json",
        "inventory.json",
        "reviews.json",
        "delivery-rules.json",
        "occasions.json",
        "users.json",
        "homepage-carousel.json",
    ]:
        payloads[filename] = json.loads((SEED_DIR / filename).read_text(encoding="utf-8"))
    return payloads


@pytest.fixture()
def catalog_services(seed_payloads):
    products = deepcopy(seed_payloads["products.json"])
    inventory = deepcopy(seed_payloads["inventory.json"])
    reviews = deepcopy(seed_payloads["reviews.json"])
    occasions = deepcopy(seed_payloads["occasions.json"])
    delivery_rules = deepcopy(seed_payloads["delivery-rules.json"])
    slides = deepcopy(seed_payloads["homepage-carousel.json"])

    product_repo = InMemoryProductRepository(products)
    inventory_repo = InMemoryInventoryRepository(inventory)
    review_repo = InMemoryReviewRepository(reviews)
    occasion_repo = InMemoryOccasionRepository(occasions)
    delivery_rule_repo = InMemoryDeliveryRuleRepository(delivery_rules)
    homepage_repo = InMemoryHomepageRepository(slides)
    moment_repo = InMemoryMomentRepository()
    review_summary_repo = InMemoryReviewSummaryRepository()

    inventory_service = InventoryService(inventory_repo)
    product_service = ProductService(product_repo, inventory_service)
    review_service = ReviewService(review_repo, product_repo, review_summary_repo)
    occasion_service = OccasionService(occasion_repo)
    delivery_rule_service = DeliveryRuleService(delivery_rule_repo)
    delivery_service = DeliveryService(delivery_rule_repo)
    homepage_service = HomepageService(
        homepage_repo,
        occasion_service,
        product_service,
        moment_repo,
    )
    image_service = FakeImageService()
    admin_service = AdminService(
        product_repo,
        product_service,
        inventory_repo,
        delivery_rule_repo,
        occasion_repo,
        homepage_service,
        image_service,
    )

    return {
        "product_service": product_service,
        "review_service": review_service,
        "occasion_service": occasion_service,
        "inventory_service": inventory_service,
        "delivery_rule_service": delivery_rule_service,
        "delivery_service": delivery_service,
        "homepage_service": homepage_service,
        "admin_service": admin_service,
        "image_service": image_service,
        "product_repo": product_repo,
        "inventory_repo": inventory_repo,
        "delivery_rule_repo": delivery_rule_repo,
        "occasion_repo": occasion_repo,
        "homepage_repo": homepage_repo,
        "moment_repo": moment_repo,
        "review_repo": review_repo,
        "review_summary_repo": review_summary_repo,
    }


@pytest.fixture()
def catalog_dependency_overrides(catalog_services):
    app.dependency_overrides[get_product_service] = lambda: catalog_services["product_service"]
    app.dependency_overrides[get_review_service] = lambda: catalog_services["review_service"]
    app.dependency_overrides[get_occasion_service] = lambda: catalog_services["occasion_service"]
    app.dependency_overrides[get_inventory_service] = lambda: catalog_services["inventory_service"]
    app.dependency_overrides[get_delivery_rule_service] = lambda: catalog_services[
        "delivery_rule_service"
    ]
    app.dependency_overrides[get_delivery_service] = lambda: catalog_services["delivery_service"]
    app.dependency_overrides[get_homepage_service] = lambda: catalog_services["homepage_service"]
    app.dependency_overrides[get_admin_service] = lambda: catalog_services["admin_service"]
    app.dependency_overrides[get_image_service] = lambda: catalog_services["image_service"]
    app.dependency_overrides[get_product_repository] = lambda: catalog_services["product_repo"]
    app.dependency_overrides[get_inventory_repository] = lambda: catalog_services["inventory_repo"]
    app.dependency_overrides[get_delivery_rule_repository] = lambda: catalog_services[
        "delivery_rule_repo"
    ]
    app.dependency_overrides[get_occasion_repository] = lambda: catalog_services["occasion_repo"]
    app.dependency_overrides[get_homepage_repository] = lambda: catalog_services["homepage_repo"]
    yield catalog_services
    app.dependency_overrides.clear()


@pytest.fixture()
def authenticated_user():
    return {
        "id": "user-001",
        "name": "Catalog Tester",
        "email": "catalog@example.com",
        "phone": "+91-9999999999",
        "role": "USER",
        "savedMoments": [
            {
                "id": "saved-001",
                "title": "Monsoon Sangeet",
                "occasion": "Sangeet",
                "budget": 6800,
                "note": "A playful co-ord balanced with metallic accessories.",
            }
        ],
        "addresses": [
            {
                "id": "addr-001",
                "label": "Home",
                "recipientName": "Catalog Tester",
                "phone": "+91-9999999999",
                "addressLine1": "11 Style Street",
                "addressLine2": "Near the Arcade",
                "city": "Bengaluru",
                "state": "Karnataka",
                "postalCode": "560001",
                "country": "India",
            },
            {
                "id": "addr-002",
                "label": "Studio",
                "recipientName": "Catalog Tester",
                "phone": "+91-9999999999",
                "addressLine1": "22 Runway Road",
                "addressLine2": "",
                "city": "Mumbai",
                "state": "Maharashtra",
                "postalCode": "400001",
                "country": "India",
            },
        ],
        "defaultAddressId": "addr-001",
        "defaultAddress": {
            "id": "addr-001",
            "label": "Home",
            "recipientName": "Catalog Tester",
            "phone": "+91-9999999999",
            "addressLine1": "11 Style Street",
            "addressLine2": "Near the Arcade",
            "city": "Bengaluru",
            "state": "Karnataka",
            "postalCode": "560001",
            "country": "India",
        },
        "createdAt": datetime.now(UTC).isoformat(),
        "updatedAt": datetime.now(UTC).isoformat(),
    }


@pytest.fixture()
def admin_user(authenticated_user):
    return {**deepcopy(authenticated_user), "role": "ADMIN", "email": "admin@example.com"}


@pytest.fixture()
def profile_service(fake_repository):
    seeded = {
        "_id": "user-001",
        "name": "Catalog Tester",
        "email": "catalog@example.com",
        "phone": "+91-9999999999",
        "role": "USER",
        "savedMoments": [],
        "addresses": [
            {
                "id": "addr-001",
                "label": "Home",
                "recipientName": "Catalog Tester",
                "phone": "+91-9999999999",
                "addressLine1": "11 Style Street",
                "addressLine2": "Near the Arcade",
                "city": "Bengaluru",
                "state": "Karnataka",
                "postalCode": "560001",
                "country": "India",
            },
            {
                "id": "addr-002",
                "label": "Studio",
                "recipientName": "Catalog Tester",
                "phone": "+91-9999999999",
                "addressLine1": "22 Runway Road",
                "addressLine2": "",
                "city": "Mumbai",
                "state": "Maharashtra",
                "postalCode": "400001",
                "country": "India",
            },
        ],
        "defaultAddressId": "addr-001",
        "createdAt": datetime.now(UTC),
        "updatedAt": datetime.now(UTC),
    }
    fake_repository.users_by_id["user-001"] = deepcopy(seeded)
    fake_repository.users_by_email[seeded["email"]] = fake_repository.users_by_id["user-001"]
    fake_repository.users_by_name[seeded["name"].strip().lower()] = fake_repository.users_by_id[
        "user-001"
    ]
    service = ProfileService(fake_repository, UserService())
    app.dependency_overrides[get_profile_service] = lambda: service
    yield service
    app.dependency_overrides.pop(get_profile_service, None)


@pytest.fixture()
def authenticated_catalog_client(catalog_dependency_overrides, authenticated_user):
    app.dependency_overrides[get_current_user] = lambda: authenticated_user

    async def _client():
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://testserver") as test_client:
            yield test_client

    return _client


@pytest.fixture()
def admin_client_factory(catalog_dependency_overrides):
    def _build(user):
        app.dependency_overrides[get_current_user] = lambda: user

        async def _client():
            transport = ASGITransport(app=app)
            async with AsyncClient(
                transport=transport, base_url="http://testserver"
            ) as test_client:
                yield test_client

        return _client

    return _build
