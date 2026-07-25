from pydantic import BaseModel, Field

STYLE_KEYWORDS = [
    "formal",
    "semi-formal",
    "casual",
    "ethnic",
    "festive",
    "minimalist",
    "bohemian",
    "streetwear",
    "elegant",
    "sporty",
    "vacation",
    "traditional",
]

SUPPORTED_CLOTHING_CATEGORIES = [
    "Shirts",
    "T-shirts",
    "Trousers",
    "Jeans",
    "Dresses",
    "Kurtas",
    "Sarees",
    "Jackets",
    "Skirts",
]

SUPPORTED_ACCESSORY_CATEGORIES = [
    "Footwear",
    "Handbags",
    "Jewellery",
    "Watches",
    "Belts",
    "Sunglasses",
    "Scarves",
]

SUPPORTED_FORMALITY_LEVELS = ["low", "medium", "elevated", "high"]
SUPPORTED_GENDERS = ["Women", "Men", "Unisex"]


class ProductTaxonomyMetadata(BaseModel):
    styles: list[str] = Field(default_factory=lambda: STYLE_KEYWORDS)
    clothingCategories: list[str] = Field(default_factory=lambda: SUPPORTED_CLOTHING_CATEGORIES)
    accessoryCategories: list[str] = Field(default_factory=lambda: SUPPORTED_ACCESSORY_CATEGORIES)
    formalityLevels: list[str] = Field(default_factory=lambda: SUPPORTED_FORMALITY_LEVELS)
    genders: list[str] = Field(default_factory=lambda: SUPPORTED_GENDERS)
