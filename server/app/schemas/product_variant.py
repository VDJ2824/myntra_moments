from pydantic import BaseModel, Field


class ProductVariantBase(BaseModel):
    sku: str = Field(min_length=4, max_length=64)
    colour: str = Field(min_length=2, max_length=80)
    colourFamily: str = Field(min_length=2, max_length=40)
    size: str = Field(min_length=1, max_length=20)
    additionalPrice: float = 0
    isActive: bool = True


class ProductVariantCreate(ProductVariantBase):
    pass


class ProductVariantPublic(ProductVariantBase):
    pass
