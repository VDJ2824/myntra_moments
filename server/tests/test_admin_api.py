from io import BytesIO

import pytest


@pytest.mark.asyncio
async def test_admin_authorization_blocks_normal_user(admin_client_factory, authenticated_user):
    async for client in admin_client_factory(authenticated_user)():
        response = await client.get("/api/admin/products")

    assert response.status_code == 403
    assert response.json()["message"] == "Admin access required."


@pytest.mark.asyncio
async def test_admin_can_create_and_update_product(admin_client_factory, admin_user):
    payload = {
        "id": "product-admin-created",
        "name": "Admin Created Dress",
        "slug": "admin-created-dress",
        "brand": "Moda Lane",
        "description": (
            "A polished event-ready dress with playful colour accents for evening styling."
        ),
        "category": "Apparel",
        "subcategory": "Dresses",
        "gender": "Women",
        "originalPrice": 4200,
        "discountedPrice": 3399,
        "occasions": ["Cocktail"],
        "styles": ["Contemporary"],
        "formalityLevel": "Elevated",
        "patterns": ["Solid"],
        "materials": ["Satin"],
        "colours": ["Coral"],
        "careInstructions": ["Dry clean"],
        "variants": [
            {
                "sku": "product-admin-created-m",
                "size": "M",
                "colour": "Coral",
                "colourFamily": "Warm",
                "additionalPrice": 0,
                "isActive": True,
            }
        ],
        "images": [
            {
                "url": "https://cdn.example.com/product.jpg",
                "publicId": "products/product",
                "alt": "Created product",
                "isPrimary": True,
                "width": 1000,
                "height": 1400,
                "format": "jpg",
                "optimizedUrls": {
                    "thumbnail": "https://cdn.example.com/product-thumb.jpg",
                    "card": "https://cdn.example.com/product-card.jpg",
                    "hero": "https://cdn.example.com/product-hero.jpg",
                },
            }
        ],
        "tags": ["featured"],
        "averageRating": 0,
        "ratingCount": 0,
        "isActive": True,
    }

    async for client in admin_client_factory(admin_user)():
        create_response = await client.post("/api/admin/products", json=payload)
        update_response = await client.patch(
            "/api/admin/products/product-admin-created",
            json={"discountedPrice": 2999, "isActive": False},
        )

    assert create_response.status_code == 200
    assert create_response.json()["data"]["product"]["id"] == "product-admin-created"
    assert update_response.status_code == 200
    assert update_response.json()["data"]["product"]["discountedPrice"] == 2999
    assert update_response.json()["data"]["product"]["isActive"] is False


@pytest.mark.asyncio
async def test_invalid_image_upload_is_rejected(admin_client_factory, admin_user):
    async for client in admin_client_factory(admin_user)():
        response = await client.post(
            "/api/admin/products/prod-001/images",
            files={"file": ("bad.txt", BytesIO(b"not-an-image"), "text/plain")},
            data={"alt": "Bad image", "isPrimary": "true"},
        )

    assert response.status_code == 400
    assert response.json()["message"] == "Invalid image MIME type."


@pytest.mark.asyncio
async def test_oversized_image_rejection(admin_client_factory, admin_user):
    large_payload = b"0" * (5 * 1024 * 1024 + 1)

    async for client in admin_client_factory(admin_user)():
        response = await client.post(
            "/api/admin/products/prod-001/images",
            files={"file": ("huge.jpg", BytesIO(large_payload), "image/jpeg")},
            data={"alt": "Huge image", "isPrimary": "true"},
        )

    assert response.status_code == 413
    assert response.json()["message"] == "Image file is too large."


@pytest.mark.asyncio
async def test_image_metadata_persistence(admin_client_factory, admin_user):
    async for client in admin_client_factory(admin_user)():
        response = await client.post(
            "/api/admin/products/prod-001/images",
            files={"file": ("look.jpg", BytesIO(b"jpeg-bytes"), "image/jpeg")},
            data={"alt": "Look image", "isPrimary": "true"},
        )

    assert response.status_code == 200
    image = response.json()["data"]["product"]["images"][-1]
    assert image["publicId"].startswith("myntra-moments/products/")
    assert image["width"] == 1200
    assert image["optimizedUrls"]["card"].endswith("-card.jpg")
