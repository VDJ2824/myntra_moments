from __future__ import annotations

import re

OCCASION_SLUGS = {"wedding", "fest", "interview", "vacation", "date-night", "casual"}
SIZE_VALUES = {"XS", "S", "M", "L", "XL", "XXL"}
COLOUR_FAMILIES = {
    "black",
    "blue",
    "brights",
    "cool",
    "earthy",
    "green",
    "grey",
    "gold",
    "metallic",
    "neutrals",
    "pastels",
    "pink",
    "purple",
    "red",
    "silver",
    "warm",
    "white",
    "yellow",
}

CATEGORY_SLUGS = {
    "belt",
    "dress",
    "ethnic-dress",
    "footwear",
    "formal-dress",
    "formal-shirt",
    "gown",
    "handbag",
    "jacket",
    "jeans",
    "jewellery",
    "kurta",
    "kurta-set",
    "lehenga",
    "laptop-bag",
    "saree",
    "scarf",
    "shirt",
    "skirt",
    "sunglasses",
    "t-shirt",
    "tie",
    "trousers",
    "watch",
}

ACCESSORY_CATEGORY_SLUGS = {
    "belt",
    "footwear",
    "handbag",
    "jewellery",
    "laptop-bag",
    "scarf",
    "sunglasses",
    "tie",
    "watch",
}

CANONICAL_OVERRIDES = {
    "casual outing": "casual",
    "date nights": "date-night",
    "date night": "date-night",
    "dresses": "dress",
    "formal shirts": "formal-shirt",
    "formal shirt": "formal-shirt",
    "formal trousers": "trousers",
    "formal trouser": "trousers",
    "formal shoes": "footwear",
    "formal shoe": "footwear",
    "formal dresses": "formal-dress",
    "formal dress": "formal-dress",
    "t shirts": "t-shirt",
    "t shirt": "t-shirt",
    "t-shirts": "t-shirt",
    "shirts": "shirt",
    "trousers": "trousers",
    "jeans": "jeans",
    "skirts": "skirt",
    "sarees": "saree",
    "lehengas": "lehenga",
    "kurtas": "kurta",
    "kurta sets": "kurta-set",
    "kurta-set": "kurta-set",
    "kurta-sets": "kurta-set",
    "blazers": "jacket",
    "blazer": "jacket",
    "jackets": "jacket",
    "footwear": "footwear",
    "shoes": "footwear",
    "heels": "footwear",
    "handbags": "handbag",
    "bags": "handbag",
    "laptop bags": "laptop-bag",
    "laptop bag": "laptop-bag",
    "jewellery": "jewellery",
    "jewelry": "jewellery",
    "watches": "watch",
    "belts": "belt",
    "ties": "tie",
    "tie": "tie",
    "sunglasses": "sunglasses",
    "scarves": "scarf",
    "cool tones": "cool",
    "warm tones": "warm",
    "bright": "brights",
    "neutral": "neutrals",
    "gray": "grey",
}

DISPLAY_BY_OCCASION_SLUG = {
    "wedding": "Wedding",
    "fest": "Fest",
    "interview": "Interview",
    "vacation": "Vacation",
    "date-night": "Date Night",
    "casual": "Casual",
}

DISPLAY_BY_CATEGORY_SLUG = {
    "belt": "Belt",
    "dress": "Dress",
    "ethnic-dress": "Ethnic Dress",
    "footwear": "Footwear",
    "formal-dress": "Formal Dress",
    "formal-shirt": "Formal Shirt",
    "gown": "Gown",
    "handbag": "Handbag",
    "jacket": "Jacket",
    "jeans": "Jeans",
    "jewellery": "Jewellery",
    "kurta": "Kurta",
    "kurta-set": "Kurta Set",
    "lehenga": "Lehenga",
    "laptop-bag": "Laptop Bag",
    "saree": "Saree",
    "scarf": "Scarf",
    "shirt": "Shirt",
    "skirt": "Skirt",
    "sunglasses": "Sunglasses",
    "t-shirt": "T-shirt",
    "tie": "Tie",
    "trousers": "Trousers",
    "watch": "Watch",
}

DEFAULT_OUTFIT_TEMPLATES = {
    "wedding": [
        {
            "name": "Wedding Core Edit",
            "requiredGroups": [["lehenga", "saree", "kurta-set"]],
            "optionalGroups": [["handbag"], ["jewellery"], ["watch"]],
            "defaultAccessorySuggestions": ["handbag", "jewellery", "watch"],
            "neutralColours": ["Gold", "Silver", "Beige", "Ivory"],
            "styleKeywords": ["Elegant", "Traditional", "Glamorous", "Festive"],
        }
    ],
    "interview": [
        {
            "name": "Sharp Interview Edit",
            "requiredGroups": [["formal-shirt", "shirt"], ["trousers", "skirt"]],
            "optionalGroups": [
                ["jacket"],
                ["watch"],
                ["belt"],
                ["tie"],
                ["laptop-bag"],
                ["footwear"],
            ],
            "defaultAccessorySuggestions": ["watch", "belt"],
            "neutralColours": ["Black", "White", "Navy"],
            "styleKeywords": ["Formal", "Minimal", "Elegant"],
        }
    ],
    "vacation": [
        {
            "name": "Travel Day Ease",
            "requiredGroups": [["dress", "t-shirt", "shirt"], ["jeans", "skirt", "trousers"]],
            "optionalGroups": [["footwear"], ["sunglasses"], ["scarf"]],
            "defaultAccessorySuggestions": ["footwear", "sunglasses"],
            "neutralColours": ["White", "Beige", "Blue"],
            "styleKeywords": ["Comfortable", "Relaxed", "Trendy"],
        }
    ],
    "fest": [
        {
            "name": "Campus Fest Pop",
            "requiredGroups": [["kurta", "dress", "t-shirt"], ["jeans", "skirt", "trousers"]],
            "optionalGroups": [["jewellery"], ["scarf"], ["footwear"]],
            "defaultAccessorySuggestions": ["jewellery", "footwear"],
            "neutralColours": ["Gold", "White", "Beige"],
            "styleKeywords": ["Trendy", "Glamorous", "Traditional"],
        }
    ],
    "date-night": [
        {
            "name": "Evening Glow",
            "requiredGroups": [["dress", "gown", "shirt"], ["trousers", "skirt"]],
            "optionalGroups": [["jewellery"], ["handbag"], ["footwear"]],
            "defaultAccessorySuggestions": ["jewellery", "handbag"],
            "neutralColours": ["Black", "Gold", "Silver"],
            "styleKeywords": ["Elegant", "Glamorous", "Minimal"],
        }
    ],
    "casual": [
        {
            "name": "Everyday Polish",
            "requiredGroups": [["t-shirt", "shirt", "kurta"], ["jeans", "trousers", "skirt"]],
            "optionalGroups": [["footwear"], ["handbag"], ["sunglasses"]],
            "defaultAccessorySuggestions": ["footwear", "handbag"],
            "neutralColours": ["White", "Black", "Blue"],
            "styleKeywords": ["Comfortable", "Relaxed", "Trendy"],
        }
    ],
}


def canonical_slug(value: str | None) -> str:
    if not value:
        return ""
    cleaned = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")
    spaced = re.sub(r"[^a-z0-9]+", " ", value.strip().lower()).strip()
    return CANONICAL_OVERRIDES.get(spaced) or CANONICAL_OVERRIDES.get(cleaned) or cleaned


def canonical_occasion(value: str | None) -> str:
    slug = canonical_slug(value).removeprefix("occasion-")
    if slug == "casual-outing":
        return "casual"
    return slug


def canonical_category(value: str | None) -> str:
    return canonical_slug(value)


def canonical_accessory(value: str | None) -> str:
    return canonical_slug(value)


def canonical_colour_family(value: str | None) -> str:
    return canonical_slug(value)


def display_occasion(slug: str) -> str:
    return DISPLAY_BY_OCCASION_SLUG.get(slug, slug.replace("-", " ").title())


def display_category(slug: str) -> str:
    return DISPLAY_BY_CATEGORY_SLUG.get(slug, slug.replace("-", " ").title())
