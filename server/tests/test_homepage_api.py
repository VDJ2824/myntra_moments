import pytest

from app.services.homepage_service import HomepageService


@pytest.mark.asyncio
async def test_homepage_data_loading(authenticated_catalog_client):
    async for client in authenticated_catalog_client():
        response = await client.get("/api/homepage")

    assert response.status_code == 200
    payload = response.json()["data"]
    assert payload["carousel"]
    assert payload["occasions"]
    assert payload["featuredProducts"]
    assert payload["featuredSavedMoment"]["title"] == "Monsoon Sangeet"


@pytest.mark.asyncio
async def test_homepage_normalizes_legacy_secondary_action(
    catalog_services, authenticated_catalog_client
):
    legacy_slide = {
        "_id": "legacy-slide",
        "title": "Legacy Brunch Edit",
        "subtitle": "A legacy slide document that still stores nested action objects.",
        "secondaryAction": {"label": "Browse Moments", "href": "/moments"},
        "image": {
            "url": "https://cdn.example.com/legacy.jpg",
            "publicId": "legacy-slide",
            "alt": "Legacy brunch slide",
            "isPrimary": True,
            "width": 1200,
            "height": 800,
            "format": "jpg",
            "optimizedUrls": {"hero": "https://cdn.example.com/legacy-hero.jpg"},
        },
        "order": 99,
        "isActive": True,
    }
    catalog_services["homepage_repo"].slides["legacy-slide"] = legacy_slide

    async for client in authenticated_catalog_client():
        response = await client.get("/api/homepage")

    assert response.status_code == 200
    slides = response.json()["data"]["carousel"]
    normalized = next(slide for slide in slides if slide["id"] == "legacy-slide")
    assert normalized["ctaLabel"] == "Browse Moments"
    assert normalized["ctaHref"] == "/moments"


@pytest.mark.asyncio
async def test_homepage_skips_malformed_slide_without_failing_endpoint(
    catalog_services, authenticated_catalog_client
):
    malformed = {
        "_id": "broken-slide",
        "title": "Broken",
        "subtitle": "Missing a usable image payload so this slide should be skipped safely.",
        "ctaLabel": "Browse Moments",
        "ctaHref": "/moments",
        "order": 100,
        "isActive": True,
    }
    catalog_services["homepage_repo"].slides["broken-slide"] = malformed

    async for client in authenticated_catalog_client():
        response = await client.get("/api/homepage")

    assert response.status_code == 200
    slides = response.json()["data"]["carousel"]
    assert all(slide["id"] != "broken-slide" for slide in slides)


def test_homepage_service_defaults_missing_secondary_action():
    payload = {
        "_id": "legacy-missing-cta",
        "title": "Legacy Missing CTA",
        "subtitle": "An older slide without CTA fields should receive a safe browse fallback.",
        "image": {
            "url": "https://cdn.example.com/fallback.jpg",
            "publicId": "legacy-missing-cta",
            "alt": "Fallback homepage slide",
            "isPrimary": True,
            "width": 1200,
            "height": 800,
            "format": "jpg",
            "optimizedUrls": {"hero": "https://cdn.example.com/fallback-hero.jpg"},
        },
        "order": 2,
        "isActive": True,
    }

    normalized = HomepageService._normalize_slide(payload)

    assert normalized["ctaLabel"] == "Browse Moments"
    assert normalized["ctaHref"] == "/moments"


@pytest.mark.asyncio
async def test_homepage_handles_legacy_saved_moment_timestamp_strings(
    catalog_services, authenticated_catalog_client
):
    catalog_services["moment_repo"].moments.append(
        {
            "_id": "moment-legacy-1",
            "userId": "user-001",
            "name": "Legacy Vacation Plan",
            "occasion": "Vacation",
            "budget": 4200,
            "requiredDate": "2026-08-03",
            "status": "active",
            "updatedAt": "2026-07-29T10:30:00Z",
            "selectedCombination": {
                "deliveryEstimateSnapshot": {
                    "deliveryStatus": "ON_TIME",
                }
            },
        }
    )

    async for client in authenticated_catalog_client():
        response = await client.get("/api/homepage")

    assert response.status_code == 200
    payload = response.json()["data"]
    assert payload["featuredSavedMoment"]["name"] == "Legacy Vacation Plan"
