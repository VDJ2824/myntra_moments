from pydantic import BaseModel, Field, field_validator

from app.schemas.inventory import SUPPORTED_WAREHOUSE_CITIES


class DeliveryRuleBase(BaseModel):
    sourceCity: str = Field(min_length=2, max_length=40)
    destinationCity: str = Field(min_length=2, max_length=40)
    estimatedDays: int = Field(ge=1, le=30)
    shippingCost: float = Field(ge=0)
    priority: int = Field(ge=1, le=10)
    isActive: bool = True

    @field_validator("sourceCity", "destinationCity")
    @classmethod
    def validate_city(cls, value: str) -> str:
        if value not in SUPPORTED_WAREHOUSE_CITIES:
            raise ValueError("Unsupported delivery city.")
        return value


class DeliveryRuleCreate(DeliveryRuleBase):
    pass


class DeliveryRulePublic(DeliveryRuleBase):
    id: str
