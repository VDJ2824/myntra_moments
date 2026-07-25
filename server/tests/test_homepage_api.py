import pytest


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
