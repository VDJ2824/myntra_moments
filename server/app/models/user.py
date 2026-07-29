from datetime import UTC, datetime
from typing import Any
from uuid import uuid4


class AddressModel(dict):
    @staticmethod
    def build(data: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": data.get("id") or str(uuid4()),
            "label": data["label"],
            "recipientName": data["recipientName"],
            "phone": data["phone"],
            "addressLine1": data["addressLine1"],
            "addressLine2": data.get("addressLine2", ""),
            "city": data["city"],
            "state": data["state"],
            "postalCode": data["postalCode"],
            "country": data["country"],
        }


class UserModel(dict):
    @staticmethod
    def build(data: dict[str, Any], password_hash: str) -> dict[str, Any]:
        now = datetime.now(UTC)
        addresses = [AddressModel.build(address) for address in data.get("addresses", [])]
        default_address_id = data.get("defaultAddressId") or (
            addresses[0]["id"] if addresses else None
        )

        return {
            "name": data["name"],
            "email": data["email"].lower(),
            "phone": data["phone"],
            "gender": data.get("gender", ""),
            "role": data.get("role", "USER"),
            "passwordHash": password_hash,
            "savedMoments": data.get("savedMoments", []),
            "addresses": addresses,
            "defaultAddressId": default_address_id,
            "createdAt": now,
            "updatedAt": now,
        }
