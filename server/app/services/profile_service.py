from uuid import uuid4

from fastapi import HTTPException, status

from app.schemas.profile import AddressUpdate, ProfileUpdateRequest
from app.services.user_service import UserService


class ProfileService:
    def __init__(self, user_repository, user_service: UserService):
        self.user_repository = user_repository
        self.user_service = user_service

    async def get_profile(self, user_id: str) -> dict:
        user = await self.user_repository.find_by_id(user_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found.")
        return self.user_service.serialize_user(user)

    async def update_profile(self, user_id: str, payload: ProfileUpdateRequest) -> dict:
        user = await self.user_repository.find_by_id(user_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found.")
        existing = await self.user_repository.find_by_email(payload.email)
        if existing and str(existing.get("_id")) != user_id and existing.get("_id") != user_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="Email already in use."
            )
        updated = await self.user_repository.update_profile(
            user_id,
            payload.model_dump(),
        )
        return self.user_service.serialize_user(updated)

    async def add_address(self, user_id: str, payload: AddressUpdate) -> dict:
        user = await self.user_repository.find_by_id(user_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found.")
        new_address = {**payload.model_dump(), "id": str(uuid4())}
        addresses = [*user.get("addresses", []), new_address]
        default_address_id = user.get("defaultAddressId") or new_address["id"]
        updated = await self.user_repository.update_profile(
            user_id,
            {"addresses": addresses, "defaultAddressId": default_address_id},
        )
        return self.user_service.serialize_user(updated)

    async def update_address(self, user_id: str, address_id: str, payload: AddressUpdate) -> dict:
        user = await self.user_repository.find_by_id(user_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found.")
        updated_addresses = []
        found = False
        for address in user.get("addresses", []):
            if address.get("id") == address_id:
                updated_addresses.append({**payload.model_dump(), "id": address_id})
                found = True
            else:
                updated_addresses.append(address)
        if not found:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Address not found.")
        updated = await self.user_repository.update_profile(
            user_id, {"addresses": updated_addresses}
        )
        return self.user_service.serialize_user(updated)

    async def delete_address(
        self, user_id: str, address_id: str, replacement_address_id: str | None
    ) -> dict:
        user = await self.user_repository.find_by_id(user_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found.")
        addresses = user.get("addresses", [])
        target = next((address for address in addresses if address.get("id") == address_id), None)
        if not target:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Address not found.")
        if user.get("defaultAddressId") == address_id:
            if not replacement_address_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Select another default address before deleting the current default.",
                )
            if replacement_address_id == address_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Replacement address must be different from the address being deleted.",
                )
            if not any(address.get("id") == replacement_address_id for address in addresses):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, detail="Replacement address not found."
                )
            default_address_id = replacement_address_id
        else:
            default_address_id = user.get("defaultAddressId")
        remaining = [address for address in addresses if address.get("id") != address_id]
        updated = await self.user_repository.update_profile(
            user_id,
            {"addresses": remaining, "defaultAddressId": default_address_id},
        )
        return self.user_service.serialize_user(updated)

    async def set_default_address(self, user_id: str, address_id: str) -> dict:
        user = await self.user_repository.find_by_id(user_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found.")
        if not any(address.get("id") == address_id for address in user.get("addresses", [])):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Address not found.")
        updated = await self.user_repository.update_profile(
            user_id, {"defaultAddressId": address_id}
        )
        return self.user_service.serialize_user(updated)
