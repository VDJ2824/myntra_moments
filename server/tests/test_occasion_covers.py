from __future__ import annotations

import importlib
import sys
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.schemas.occasion import OccasionPublic

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

sync_script = importlib.import_module("backend.scripts.sync_cloudinary_images")


def build_cover(public_id: str, label: str) -> dict:
    return {
        "url": f"https://cdn.example.com/{public_id}.jpg",
        "publicId": public_id,
        "alt": label,
        "isPrimary": True,
        "imageStatus": "ready",
        "width": 1200,
        "height": 1500,
        "format": "jpg",
        "optimizedUrls": {
            "thumbnail": f"https://cdn.example.com/{public_id}-thumb.jpg",
            "card": f"https://cdn.example.com/{public_id}-card.jpg",
            "hero": f"https://cdn.example.com/{public_id}-hero.jpg",
            "detail": f"https://cdn.example.com/{public_id}-detail.jpg",
        },
        "thumbnailUrl": f"https://cdn.example.com/{public_id}-thumb.jpg",
        "cardUrl": f"https://cdn.example.com/{public_id}-card.jpg",
        "detailUrl": f"https://cdn.example.com/{public_id}-detail.jpg",
    }


def test_occasion_schema_accepts_gendered_hero_images():
    payload = {
        "id": "occasion-wedding",
        "name": "Wedding",
        "slug": "wedding",
        "description": "Elevated celebratory styling that remains practical.",
        "gradientStart": "#8E2DE2",
        "gradientEnd": "#E94057",
        "accentColour": "#FFD1DC",
        "heroImage": build_cover("occasion-wedding-default", "Wedding default cover"),
        "heroImages": {
            "Women": build_cover("occasion-wedding-women", "Woman styled for the Wedding moment"),
            "Men": build_cover("occasion-wedding-men", "Man styled for the Wedding moment"),
        },
        "supportedCategories": ["Sarees"],
        "suggestedAccessoryTypes": ["Jewellery"],
        "styleKeywords": ["elegant"],
        "outfitTemplates": [],
        "formalityLevel": "high",
        "isActive": True,
    }

    occasion = OccasionPublic(**payload)

    assert occasion.heroImage.publicId == "occasion-wedding-default"
    assert occasion.heroImages.Women.publicId == "occasion-wedding-women"
    assert occasion.heroImages.Men.publicId == "occasion-wedding-men"


def test_occasion_schema_allows_missing_one_gender_cover():
    payload = {
        "id": "occasion-casual",
        "name": "Casual",
        "slug": "casual",
        "description": "Balanced everyday looks for shopping plans and quick outings.",
        "gradientStart": "#FF9966",
        "gradientEnd": "#FF5E62",
        "accentColour": "#FFE4D8",
        "heroImage": build_cover("occasion-casual-default", "Casual default cover"),
        "heroImages": {
            "Women": build_cover("occasion-casual-women", "Woman styled for the Casual moment"),
            "Men": None,
        },
        "supportedCategories": ["T-Shirts"],
        "suggestedAccessoryTypes": ["Sneakers"],
        "styleKeywords": ["comfortable"],
        "outfitTemplates": [],
        "formalityLevel": "low",
        "isActive": True,
    }

    occasion = OccasionPublic(**payload)

    assert occasion.heroImages.Women.publicId == "occasion-casual-women"
    assert occasion.heroImages.Men is None


@pytest.mark.asyncio
async def test_occasions_endpoint_returns_gendered_covers(catalog_dependency_overrides):
    occasions = catalog_dependency_overrides["occasion_repo"].occasions
    for occasion in occasions.values():
        occasion["heroImage"] = build_cover(
            f"{occasion['id']}-default", f"{occasion['name']} default cover"
        )
        occasion["heroImages"] = {
            "Women": build_cover(
                f"{occasion['id']}-women", f"Woman styled for the {occasion['name']} moment"
            ),
            "Men": build_cover(
                f"{occasion['id']}-men", f"Man styled for the {occasion['name']} moment"
            ),
        }

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get("/api/occasions")

    assert response.status_code == 200
    payload = response.json()["data"]["occasions"]
    assert len(payload) == 6
    assert all(occasion["heroImage"]["publicId"].endswith("-default") for occasion in payload)
    assert all(
        occasion["heroImages"]["Women"]["publicId"].endswith("-women")
        for occasion in payload
    )
    assert all(occasion["heroImages"]["Men"]["publicId"].endswith("-men") for occasion in payload)


@pytest.mark.asyncio
async def test_homepage_preserves_gendered_covers(
    authenticated_catalog_client, catalog_dependency_overrides
):
    occasions = catalog_dependency_overrides["occasion_repo"].occasions
    for occasion in occasions.values():
        occasion["heroImage"] = build_cover(
            f"{occasion['id']}-default", f"{occasion['name']} default cover"
        )
        occasion["heroImages"] = {
            "Women": build_cover(
                f"{occasion['id']}-women", f"Woman styled for the {occasion['name']} moment"
            ),
            "Men": build_cover(
                f"{occasion['id']}-men", f"Man styled for the {occasion['name']} moment"
            ),
        }

    async for client in authenticated_catalog_client():
        response = await client.get("/api/homepage")

    assert response.status_code == 200
    payload = response.json()["data"]["occasions"]
    assert len(payload) == 6
    assert all("heroImages" in occasion for occasion in payload)
    assert all(occasion["heroImages"]["Women"]["cardUrl"] for occasion in payload)
    assert all(occasion["heroImages"]["Men"]["cardUrl"] for occasion in payload)


def test_link_existing_cover_sync_makes_no_upload_calls(monkeypatch):
    manifest = [
        {
            "productId": "occasion-vacation-men",
            "productName": "Vacation Men cover image",
            "category": "Occasions",
            "expectedFilename": "occasion-vacation-men-cover.jpg",
            "publicId": "",
            "cloudinaryUrl": "",
            "status": "pending",
        }
    ]
    image_index = {
        "occasion-vacation-men-cover": sync_script.IMAGE_DIR / "occasion-vacation-men-cover.jpg"
    }
    upload_calls: list[str] = []

    def fail_upload(*args, **kwargs):
        upload_calls.append("upload")
        raise AssertionError("upload should not be called in link-existing mode")

    monkeypatch.setattr(sync_script, "upload_image", fail_upload)
    monkeypatch.setattr(
        sync_script,
        "optimized_urls",
        lambda public_id, image_kind="product": {
            "thumbnail": f"https://cdn.example.com/{public_id}-thumb.jpg",
            "card": f"https://cdn.example.com/{public_id}-card.jpg",
            "hero": f"https://cdn.example.com/{public_id}-hero.jpg",
            "detail": f"https://cdn.example.com/{public_id}-detail.jpg",
        },
    )
    monkeypatch.setattr(
        sync_script,
        "find_existing_asset",
        lambda entry: (
            {
                "public_id": "myntra_moments/occasion-vacation-men-cover",
                "secure_url": "https://res.cloudinary.com/demo/image/upload/occasion-vacation-men-cover.jpg",
                "width": 1200,
                "height": 1500,
                "format": "jpg",
            },
            [],
        ),
    )

    summary = sync_script.sync_manifest(
        manifest,
        dry_run=False,
        link_existing=True,
        overwrite=False,
        repair_metadata=False,
        sync_occasion_covers=True,
        image_index=image_index,
    )

    assert upload_calls == []
    assert summary["covers"]["linked"] == ["occasion-vacation-men"]
    assert manifest[0]["publicId"] == "myntra_moments/occasion-vacation-men-cover"


def test_cover_only_sync_is_idempotent_and_leaves_products_unchanged(monkeypatch):
    manifest = [
        {
            "productId": "prod-001",
            "productName": "Product One",
            "category": "Dresses",
            "expectedFilename": "prod-001-main.jpg",
            "publicId": "prod-001-main",
            "cloudinaryUrl": "https://cdn.example.com/prod-001-main.jpg",
            "status": "ready",
        },
        {
            "productId": "occasion-casual-women",
            "productName": "Casual Women cover image",
            "category": "Occasions",
            "expectedFilename": "occasion-casual-women-cover.jpg",
            "publicId": "occasion-casual-women-cover",
            "cloudinaryUrl": "https://cdn.example.com/occasion-casual-women-cover.jpg",
            "status": "ready",
        },
    ]

    called = {"find_existing": 0}

    def fake_find_existing(entry):
        called["find_existing"] += 1
        return None, []

    monkeypatch.setattr(sync_script, "find_existing_asset", fake_find_existing)

    summary = sync_script.sync_manifest(
        manifest,
        dry_run=False,
        link_existing=True,
        overwrite=False,
        repair_metadata=False,
        sync_occasion_covers=True,
        image_index={},
    )

    assert called["find_existing"] == 0
    assert summary["covers"]["already_linked"] == ["occasion-casual-women"]
    assert summary["products_changed"] is False
    assert manifest[0]["cloudinaryUrl"] == "https://cdn.example.com/prod-001-main.jpg"
