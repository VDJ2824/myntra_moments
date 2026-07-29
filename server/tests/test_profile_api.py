import pytest

from app.api.dependencies.auth import get_current_user
from app.main import app


@pytest.mark.asyncio
async def test_profile_requires_authenticated_user(client, profile_service):
    response = await client.get("/api/profile/me")

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_profile_returns_only_current_user(client, profile_service):
    app.dependency_overrides[get_current_user] = (
        lambda: profile_service.user_service.serialize_user(
            profile_service.user_repository.users_by_id["user-001"]
        )
    )

    response = await client.get("/api/profile/me")

    assert response.status_code == 200
    payload = response.json()
    assert payload["data"]["user"]["id"] == "user-001"
    assert "passwordHash" not in payload["data"]["user"]


@pytest.mark.asyncio
async def test_profile_gender_updates_and_returns_saved_value(client, profile_service):
    app.dependency_overrides[get_current_user] = lambda: {"id": "user-001", "role": "USER"}

    response = await client.patch(
        "/api/profile/me",
        json={
            "name": "Catalog Tester",
            "email": "catalog@example.com",
            "phone": "+91-9999999999",
            "gender": "Woman",
        },
    )

    assert response.status_code == 200
    assert response.json()["data"]["user"]["gender"] == "Woman"
    assert profile_service.user_repository.users_by_id["user-001"]["gender"] == "Woman"


@pytest.mark.asyncio
async def test_add_and_set_default_address(client, profile_service):
    app.dependency_overrides[get_current_user] = lambda: {"id": "user-001", "role": "USER"}

    create_response = await client.post(
        "/api/profile/me/addresses",
        json={
            "label": "Parents",
            "recipientName": "Catalog Tester",
            "phone": "+91-9999999999",
            "addressLine1": "44 Celebration Street",
            "addressLine2": "Floor 3",
            "city": "Pune",
            "state": "Maharashtra",
            "postalCode": "411001",
            "country": "India",
        },
    )

    assert create_response.status_code == 200
    created_user = create_response.json()["data"]["user"]
    new_address_id = next(
        address["id"] for address in created_user["addresses"] if address["label"] == "Parents"
    )

    set_default_response = await client.post(
        "/api/profile/me/addresses/default", json={"addressId": new_address_id}
    )

    assert set_default_response.status_code == 200
    assert set_default_response.json()["data"]["user"]["defaultAddressId"] == new_address_id


@pytest.mark.asyncio
async def test_prevent_deleting_default_address_without_replacement(client, profile_service):
    app.dependency_overrides[get_current_user] = lambda: {"id": "user-001", "role": "USER"}

    response = await client.request("DELETE", "/api/profile/me/addresses/addr-001", json={})

    assert response.status_code == 400
    assert (
        response.json()["message"]
        == "Select another default address before deleting the current default."
    )


@pytest.mark.asyncio
async def test_delete_default_address_with_replacement(client, profile_service):
    app.dependency_overrides[get_current_user] = lambda: {"id": "user-001", "role": "USER"}

    response = await client.request(
        "DELETE",
        "/api/profile/me/addresses/addr-001",
        json={"replacementAddressId": "addr-002"},
    )

    assert response.status_code == 200
    payload = response.json()["data"]["user"]
    assert payload["defaultAddressId"] == "addr-002"
    assert all(address["id"] != "addr-001" for address in payload["addresses"])
