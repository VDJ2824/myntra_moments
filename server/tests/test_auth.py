import pytest


@pytest.mark.asyncio
async def test_register_restore_profile_and_logout_flow(client):
    registration_payload = {
        "name": "Test User",
        "email": "test@example.com",
        "phone": "+91-9999999999",
        "gender": "Woman",
        "password": "Password123!",
        "addresses": [
            {
                "label": "Home",
                "recipientName": "Test User",
                "phone": "+91-9999999999",
                "addressLine1": "42 MG Road",
                "addressLine2": "Near Metro",
                "city": "Bengaluru",
                "state": "Karnataka",
                "postalCode": "560001",
                "country": "India",
            }
        ],
    }

    register_response = await client.post("/api/auth/register", json=registration_payload)
    assert register_response.status_code == 201
    assert register_response.cookies.get("myntra_moments_token")

    me_response = await client.get("/api/auth/me")
    assert me_response.status_code == 200
    assert me_response.json()["data"]["user"]["email"] == "test@example.com"
    assert me_response.json()["data"]["user"]["gender"] == "Woman"

    profile_response = await client.get("/api/profile/me")
    assert profile_response.status_code == 200
    assert profile_response.json()["data"]["user"]["defaultAddress"]["city"] == "Bengaluru"

    logout_response = await client.post("/api/auth/logout")
    assert logout_response.status_code == 200


@pytest.mark.asyncio
async def test_login_with_existing_user(client):
    registration_payload = {
        "name": "Login User",
        "email": "login@example.com",
        "phone": "+91-8888888888",
        "password": "Password123!",
        "addresses": [
            {
                "label": "Home",
                "recipientName": "Login User",
                "phone": "+91-8888888888",
                "addressLine1": "11 Brigade Road",
                "addressLine2": "",
                "city": "Bengaluru",
                "state": "Karnataka",
                "postalCode": "560025",
                "country": "India",
            }
        ],
    }

    await client.post("/api/auth/register", json=registration_payload)
    await client.post("/api/auth/logout")

    login_response = await client.post(
        "/api/auth/login", json={"name": "Login User", "password": "Password123!"}
    )

    assert login_response.status_code == 200
    assert login_response.json()["data"]["user"]["name"] == "Login User"


@pytest.mark.asyncio
async def test_login_rejects_unknown_name(client):
    response = await client.post(
        "/api/auth/login", json={"name": "Unknown User", "password": "Password123!"}
    )

    assert response.status_code == 401
    assert response.json()["message"] == "Invalid name or password."
