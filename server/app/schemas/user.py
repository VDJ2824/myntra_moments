from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.schemas.enums import UserGender, UserRole


class AddressBase(BaseModel):
    label: str = Field(min_length=1, max_length=40)
    recipientName: str = Field(min_length=1, max_length=120)
    phone: str = Field(min_length=7, max_length=20)
    addressLine1: str = Field(min_length=3, max_length=180)
    addressLine2: str = Field(default="", max_length=180)
    city: str = Field(min_length=2, max_length=80)
    state: str = Field(min_length=2, max_length=80)
    postalCode: str = Field(min_length=3, max_length=20)
    country: str = Field(min_length=2, max_length=80)


class AddressCreate(AddressBase):
    pass


class AddressPublic(AddressBase):
    id: str


class UserPublic(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    name: str
    email: EmailStr
    phone: str
    gender: UserGender = ""
    role: UserRole = "USER"
    addresses: list[AddressPublic]
    defaultAddressId: str | None = None
    defaultAddress: AddressPublic | None = None
    createdAt: datetime
    updatedAt: datetime


class UserEnvelope(BaseModel):
    user: UserPublic
