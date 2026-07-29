from pydantic import BaseModel, EmailStr, Field, model_validator

from app.schemas.enums import UserGender
from app.schemas.user import AddressCreate


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str = Field(min_length=7, max_length=20)
    gender: UserGender = ""
    password: str = Field(min_length=8, max_length=128)
    addresses: list[AddressCreate] = Field(default_factory=list)
    defaultAddressId: str | None = None

    @model_validator(mode="after")
    def ensure_address(self):
        if not self.addresses:
            raise ValueError("At least one address is required.")
        return self


class LoginRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=128)
