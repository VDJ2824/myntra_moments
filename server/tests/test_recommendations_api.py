from datetime import UTC, datetime

import pytest
from httpx import ASGITransport, AsyncClient

from app.ai.schemas import AICandidateScoreEnvelope
from app.api.dependencies.auth import get_current_user
from app.api.dependencies.catalog import get_recommendation_service
from app.main import app
from app.services.recommendation_service import RecommendationService


class StubUserRepository:
    async def find_by_id(self, user_id: str):
        return {
            "_id": user_id,
            "gender": "Woman",
            "addresses": [
                {
                    "id": "addr-001",
                    "label": "Home",
                    "recipientName": "Moment Tester",
                    "phone": "+91-9999999999",
                    "addressLine1": "11 Style Street",
                    "addressLine2": "",
                    "city": "Bengaluru",
                    "state": "Karnataka",
                    "postalCode": "560001",
                    "country": "India",
                }
            ],
            "defaultAddressId": "addr-001",
            "createdAt": datetime.now(UTC),
            "updatedAt": datetime.now(UTC),
        }


class StubAIService:
    async def score_candidates(self, payload):
        return AICandidateScoreEnvelope(provider="heuristic", usedFallback=True, scores=[])


@pytest.mark.asyncio
async def test_generate_recommendation_route(catalog_dependency_overrides):
    recommendation_service = RecommendationService(
        catalog_dependency_overrides["product_repo"],
        catalog_dependency_overrides["occasion_repo"],
        StubUserRepository(),
        catalog_dependency_overrides["product_service"],
        catalog_dependency_overrides["inventory_service"],
        catalog_dependency_overrides["delivery_service"],
        StubAIService(),
    )
    app.dependency_overrides[get_recommendation_service] = lambda: recommendation_service
    app.dependency_overrides[get_current_user] = lambda: {"id": "user-001", "role": "USER"}

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.post(
            "/api/recommendations/generate",
            json={
                "occasionId": "occasion-wedding",
                "occasionSlug": "wedding",
                "occasion": "Wedding",
                "requiredDate": "2026-07-29",
                "maximumBudget": 12000,
                "preferredColours": ["Gold", "Red"],
                "avoidedColours": [],
                "accessoryCategories": ["Handbag", "Jewellery", "Watch"],
                "size": "M",
                "deliveryAddressId": "addr-001",
                "styleKeywords": ["traditional", "elegant"],
                "title": "Wedding Builder Test",
            },
        )

    assert response.status_code == 200
    payload = response.json()["data"]["recommendation"]
    assert payload["title"] == "Wedding Builder Test"
    assert payload["combinations"]
    assert payload["deliveryAddressId"] == "addr-001"
    assert payload["combinations"][0]["selectedProducts"]

    app.dependency_overrides.pop(get_recommendation_service, None)
    app.dependency_overrides.pop(get_current_user, None)
