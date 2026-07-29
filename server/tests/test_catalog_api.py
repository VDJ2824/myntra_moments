import pytest
from httpx import ASGITransport, AsyncClient

from app.api.dependencies.auth import get_current_user
from app.main import app


@pytest.mark.asyncio
async def test_product_pagination(seed_payloads, catalog_dependency_overrides):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get("/api/products?page=1&pageSize=5")

    assert response.status_code == 200
    payload = response.json()["data"]
    assert len(payload["products"]) == 5
    assert payload["meta"]["total"] == 368
    assert payload["meta"]["pageSize"] == 5
    assert payload["meta"]["hasNextPage"] is True


@pytest.mark.asyncio
async def test_product_filters_and_sorting(catalog_dependency_overrides):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get(
            "/api/products?occasion=Wedding&category=Sarees&colourFamily=Red&style=traditional&sort=price_desc"
        )

    assert response.status_code == 200
    products = response.json()["data"]["products"]
    assert products
    assert all("Wedding" in product["occasions"] for product in products)
    assert all(product["category"] == "Sarees" for product in products)
    assert all("traditional" in product["styles"] for product in products)
    prices = [product["discountedPrice"] for product in products]
    assert prices == sorted(prices, reverse=True)


@pytest.mark.asyncio
async def test_multiple_simultaneous_filters(catalog_dependency_overrides):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get(
            "/api/products?category=Kurta%20Sets&size=M&brand=Libas&minPrice=2000&maxPrice=3000&minRating=0&sort=price_asc"
        )

    assert response.status_code == 200
    products = response.json()["data"]["products"]
    assert products
    for product in products:
        assert product["category"] == "Kurta Sets"
        assert product["brand"] == "Libas"
        assert any(variant["size"] == "M" for variant in product["variants"])
        assert 2000 <= product["discountedPrice"] <= 3000


@pytest.mark.asyncio
async def test_invalid_filter_input_returns_422(catalog_dependency_overrides):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get("/api/products?sort=unsupported")

    assert response.status_code == 422
    assert response.json()["success"] is False


@pytest.mark.asyncio
async def test_product_detail_and_reviews(catalog_dependency_overrides):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        list_response = await client.get("/api/products?page=1&pageSize=1")
        slug = list_response.json()["data"]["products"][0]["slug"]
        detail_response = await client.get(f"/api/products/{slug}")

    assert detail_response.status_code == 200
    product = detail_response.json()["data"]["product"]
    assert product["slug"] == slug
    assert product["inventory"]
    assert product["images"]


@pytest.mark.asyncio
async def test_review_authorization_and_rating_aggregation(
    catalog_dependency_overrides, authenticated_user
):
    app.dependency_overrides[get_current_user] = lambda: authenticated_user
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        review_payload = {
            "rating": 5,
            "title": "Excellent wedding accessory",
            "comment": (
                "Very polished finish and the accessory stayed elegant through a full event."
            ),
            "fitFeedback": "True to size",
            "qualityFeedback": "Premium fabric",
            "colourAccuracy": "Matches photos",
            "images": [],
        }
        create_response = await client.post("/api/products/prod-024/reviews", json=review_payload)
        assert create_response.status_code == 201
        created_review = create_response.json()["data"]

        update_response = await client.patch(
            f"/api/reviews/{created_review['id']}",
            json={
                "rating": 4,
                "comment": "Still great, just slightly warmer in tone than expected.",
            },
        )
        assert update_response.status_code == 200

        reviews_response = await client.get("/api/products/prod-024/reviews")
        assert reviews_response.status_code == 200
        assert any(
            review["id"] == created_review["id"]
            for review in reviews_response.json()["data"]["reviews"]
        )

        product_response = await client.get("/api/products/house-of-pataudi-rose-gold-mesh-watch")
        assert product_response.status_code == 200
        assert product_response.json()["data"]["product"]["averageRating"] >= 4

    app.dependency_overrides.pop(get_current_user, None)


@pytest.mark.asyncio
async def test_review_cannot_modify_another_users_review(
    catalog_dependency_overrides, authenticated_user
):
    app.dependency_overrides[get_current_user] = lambda: authenticated_user
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.patch(
            "/api/reviews/rev-002-1",
            json={"rating": 3, "comment": "Trying to edit another review"},
        )

    assert response.status_code == 403
    app.dependency_overrides.pop(get_current_user, None)


@pytest.mark.asyncio
async def test_review_validation_and_invalid_product(
    catalog_dependency_overrides, authenticated_user
):
    app.dependency_overrides[get_current_user] = lambda: authenticated_user
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        invalid_rating = await client.post(
            "/api/products/prod-001/reviews",
            json={
                "rating": 7,
                "title": "Too high",
                "comment": (
                    "This should fail because the rating is invalid and outside the accepted range."
                ),
                "fitFeedback": "True to size",
                "qualityFeedback": "Premium fabric",
                "colourAccuracy": "Matches photos",
                "images": [],
            },
        )
        invalid_product = await client.post(
            "/api/products/unknown-product/reviews",
            json={
                "rating": 4,
                "title": "Unknown product",
                "comment": (
                    "This should fail because the product identifier "
                    "does not exist in the catalogue."
                ),
                "fitFeedback": "True to size",
                "qualityFeedback": "Premium fabric",
                "colourAccuracy": "Matches photos",
                "images": [],
            },
        )

    assert invalid_rating.status_code == 422
    assert invalid_product.status_code == 404
    app.dependency_overrides.pop(get_current_user, None)


@pytest.mark.asyncio
async def test_occasions_endpoint(catalog_dependency_overrides):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get("/api/occasions")

    assert response.status_code == 200
    occasions = response.json()["data"]["occasions"]
    assert len(occasions) == 6
    slugs = {occasion["slug"] for occasion in occasions}
    assert slugs == {"wedding", "interview", "fest", "vacation", "date-night", "casual"}
    names = {occasion["name"] for occasion in occasions}
    assert names == {"Wedding", "Interview", "College Fest", "Vacation", "Date Night", "Casual"}
