from pydantic import BaseModel, EmailStr, Field, model_validator

from app.schemas.enums import UserGender
from app.schemas.user import AddressPublic, UserPublic


class AddressUpdate(BaseModel):
    label: str = Field(min_length=1, max_length=40)
    recipientName: str = Field(min_length=1, max_length=120)
    phone: str = Field(min_length=7, max_length=20)
    addressLine1: str = Field(min_length=3, max_length=180)
    addressLine2: str = Field(default="", max_length=180)
    city: str = Field(min_length=2, max_length=80)
    state: str = Field(min_length=2, max_length=80)
    postalCode: str = Field(min_length=3, max_length=20)
    country: str = Field(min_length=2, max_length=80)


class ProfileUpdateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str = Field(min_length=7, max_length=20)
    gender: UserGender = ""


class AddressEnvelope(BaseModel):
    address: AddressPublic


class AddressListEnvelope(BaseModel):
    addresses: list[AddressPublic]
    defaultAddressId: str | None = None


class ProfileEnvelope(BaseModel):
    user: UserPublic


class SetDefaultAddressRequest(BaseModel):
    addressId: str = Field(min_length=2)


class AddressDeleteGuard(BaseModel):
    replacementAddressId: str | None = None

    @model_validator(mode="after")
    def allow_optional_replacement(self):
        return self
