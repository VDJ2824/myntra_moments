from datetime import datetime

from pydantic import BaseModel, Field, field_validator

SUPPORTED_WAREHOUSE_CITIES = [
    "Delhi",
    "Mumbai",
    "Bengaluru",
    "Pune",
    "Kolkata",
    "Chandigarh",
]


class InventoryRecordBase(BaseModel):
    sku: str = Field(min_length=4, max_length=64)
    warehouse: str = Field(min_length=2, max_length=80)
    city: str = Field(min_length=2, max_length=40)
    quantity: int = Field(ge=0)
    dispatchHours: int = Field(ge=1, le=240)

    @field_validator("city")
    @classmethod
    def validate_city(cls, value: str) -> str:
        if value not in SUPPORTED_WAREHOUSE_CITIES:
            raise ValueError("Unsupported warehouse city.")
        return value


class InventoryRecordCreate(InventoryRecordBase):
    pass


class InventoryRecordPublic(InventoryRecordBase):
    updatedAt: datetime
