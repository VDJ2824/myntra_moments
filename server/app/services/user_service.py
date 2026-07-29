from bson import ObjectId

from app.schemas.user import UserPublic


class UserService:
    def serialize_user(self, user_document: dict) -> dict:
        default_address = None
        for address in user_document.get("addresses", []):
            if address.get("id") == user_document.get("defaultAddressId"):
                default_address = address
                break

        raw_identifier = user_document.get("_id") or user_document.get("id")
        payload = {
            "id": str(raw_identifier) if isinstance(raw_identifier, ObjectId) else raw_identifier,
            "name": user_document["name"],
            "email": user_document["email"],
            "phone": user_document["phone"],
            "gender": user_document.get("gender", ""),
            "role": user_document.get("role", "USER"),
            "savedMoments": user_document.get("savedMoments", []),
            "addresses": user_document.get("addresses", []),
            "defaultAddressId": user_document.get("defaultAddressId"),
            "defaultAddress": default_address,
            "createdAt": user_document["createdAt"],
            "updatedAt": user_document["updatedAt"],
        }
        return UserPublic(**payload).model_dump(mode="json")
