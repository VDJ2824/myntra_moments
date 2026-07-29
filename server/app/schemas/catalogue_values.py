from __future__ import annotations

import re

OCCASION_SLUGS = {"wedding", "fest", "interview", "vacation", "date-night", "casual"}
SIZE_VALUES = {"FREE", "XS", "S", "M", "L", "XL", "XXL"}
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
    "backpack",
    "dress",
    "ethnic-dress",
    "footwear",
    "formal-dress",
    "formal-shirt",
    "gown",
    "groom-brooch",
    "groom-necklace",
    "handbag",
    "indo-western-set",
    "jacket",
    "jeans",
    "jewellery",
    "kurta",
    "kurta-set",
    "lehenga",
    "laptop-bag",
    "mojari",
    "saree",
    "scarf",
    "sherwani",
    "shirt",
    "skirt",
    "sunglasses",
    "t-shirt",
    "tie",
    "top",
    "trolley-bag",
    "trousers",
    "watch",
    "wedding-loafer",
    "shorts",
}

ACCESSORY_CATEGORY_SLUGS = {
    "belt",
    "backpack",
    "footwear",
    "groom-brooch",
    "groom-necklace",
    "handbag",
    "jewellery",
    "laptop-bag",
    "mojari",
    "scarf",
    "sunglasses",
    "tie",
    "trolley-bag",
    "watch",
    "wedding-loafer",
}

NO_PREFERENCE_TOKENS = {
    "",
    "any",
    "none",
    "no preference",
    "no-preference",
    "not specified",
}

CANONICAL_OVERRIDES = {
    "casual outing": "casual",
    "date nights": "date-night",
    "date night": "date-night",
    "college fest": "fest",
    "festival": "fest",
    "fest": "fest",
    "graphic t shirts": "t-shirt",
    "graphic t shirt": "t-shirt",
    "dresses": "dress",
    "casual dresses": "dress",
    "summer dresses": "dress",
    "formal shirts": "formal-shirt",
    "formal shirt": "formal-shirt",
    "formal trousers": "trousers",
    "formal trouser": "trousers",
    "formal shoes": "footwear",
    "block heel": "footwear",
    "block heels": "footwear",
    "formal flat": "footwear",
    "formal flats": "footwear",
    "pencil skirt": "skirt",
    "pencil skirts": "skirt",
    "formal shoe": "footwear",
    "formal dresses": "formal-dress",
    "formal dress": "formal-dress",
    "t shirts": "t-shirt",
    "t shirt": "t-shirt",
    "t-shirts": "t-shirt",
    "graphic tees": "t-shirt",
    "graphic tee": "t-shirt",
    "tops": "top",
    "trendy tops": "top",
    "stylish tops": "top",
    "casual tops": "top",
    "casual shirts": "shirt",
    "casual shirt": "shirt",
    "shirts": "shirt",
    "trousers": "trousers",
    "casual trousers": "trousers",
    "jeans": "jeans",
    "skirts": "skirt",
    "shorts": "shorts",
    "sarees": "saree",
    "lehengas": "lehenga",
    "kurtas": "kurta",
    "kurta sets": "kurta-set",
    "kurta-set": "kurta-set",
    "kurta-sets": "kurta-set",
    "sherwani": "sherwani",
    "sherwanis": "sherwani",
    "indo western set": "indo-western-set",
    "indo western sets": "indo-western-set",
    "indo-western set": "indo-western-set",
    "indo-western sets": "indo-western-set",
    "mojari": "mojari",
    "mojaris": "mojari",
    "wedding loafer": "wedding-loafer",
    "wedding loafers": "wedding-loafer",
    "groom brooch": "groom-brooch",
    "groom brooches": "groom-brooch",
    "groom necklace": "groom-necklace",
    "groom necklaces": "groom-necklace",
    "blazers": "jacket",
    "blazer": "jacket",
    "jackets": "jacket",
    "sandals": "footwear",
    "sandal": "footwear",
    "casual shoes": "footwear",
    "casual shoe": "footwear",
    "sneakers": "footwear",
    "sneaker": "footwear",
    "footwear": "footwear",
    "shoes": "footwear",
    "heels": "footwear",
    "handbags": "handbag",
    "purses": "handbag",
    "purse": "handbag",
    "backpacks": "backpack",
    "backpack": "backpack",
    "trolley bags": "trolley-bag",
    "trolley bag": "trolley-bag",
    "bags": "handbag",
    "laptop bags": "laptop-bag",
    "laptop bag": "laptop-bag",
    "jewellery": "jewellery",
    "jewelry": "jewellery",
    "chains": "jewellery",
    "chain": "jewellery",
    "necklaces": "jewellery",
    "necklace": "jewellery",
    "earrings": "jewellery",
    "earring": "jewellery",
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
    "fest": "College Fest",
    "interview": "Interview",
    "vacation": "Vacation",
    "date-night": "Date Night",
    "casual": "Casual",
}

DISPLAY_BY_CATEGORY_SLUG = {
    "belt": "Belt",
    "backpack": "Backpack",
    "dress": "Dress",
    "ethnic-dress": "Ethnic Dress",
    "footwear": "Footwear",
    "formal-dress": "Formal Dress",
    "formal-shirt": "Formal Shirt",
    "gown": "Gown",
    "groom-brooch": "Groom Brooch",
    "groom-necklace": "Groom Necklace",
    "handbag": "Handbag",
    "indo-western-set": "Indo-Western Set",
    "jacket": "Jacket",
    "jeans": "Jeans",
    "jewellery": "Jewellery",
    "kurta": "Kurta",
    "kurta-set": "Kurta Set",
    "lehenga": "Lehenga",
    "laptop-bag": "Laptop Bag",
    "mojari": "Mojari",
    "saree": "Saree",
    "scarf": "Scarf",
    "sherwani": "Sherwani",
    "shirt": "Shirt",
    "skirt": "Skirt",
    "sunglasses": "Sunglasses",
    "t-shirt": "T-shirt",
    "tie": "Tie",
    "top": "Top",
    "trolley-bag": "Trolley Bag",
    "trousers": "Trousers",
    "watch": "Watch",
    "wedding-loafer": "Wedding Loafer",
    "shorts": "Shorts",
}

DEFAULT_OUTFIT_TEMPLATES = {
    "wedding": [
        {
            "name": "Wedding Core Edit",
            "requiredGroups": [["lehenga", "saree", "kurta-set", "sherwani", "indo-western-set"]],
            "optionalGroups": [
                ["handbag"],
                ["jewellery", "groom-brooch", "groom-necklace"],
                ["watch"],
                ["mojari", "wedding-loafer"],
            ],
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
            "requiredGroups": [["dress", "t-shirt", "top", "shirt"], ["shorts", "trousers"]],
            "optionalGroups": [["footwear"], ["sunglasses"], ["trolley-bag"]],
            "defaultAccessorySuggestions": ["footwear", "sunglasses", "trolley-bag"],
            "neutralColours": ["White", "Beige", "Blue"],
            "styleKeywords": ["Comfortable", "Relaxed", "Trendy"],
        }
    ],
    "fest": [
        {
            "name": "Campus Fest Pop",
            "requiredGroups": [["dress", "t-shirt", "top", "shirt"], ["jeans", "skirt"]],
            "optionalGroups": [["handbag"], ["jewellery"], ["sunglasses"], ["footwear"]],
            "defaultAccessorySuggestions": ["jewellery", "footwear"],
            "neutralColours": ["Gold", "White", "Beige"],
            "styleKeywords": ["Trendy", "Glamorous", "Traditional"],
        }
    ],
    "date-night": [
        {
            "name": "Evening Glow",
            "requiredGroups": [["dress", "gown", "shirt", "top"], ["trousers", "jeans", "skirt"]],
            "optionalGroups": [["jacket"], ["jewellery"], ["handbag"], ["footwear"], ["watch"]],
            "defaultAccessorySuggestions": ["jewellery", "handbag"],
            "neutralColours": ["Black", "Gold", "Silver"],
            "styleKeywords": ["Elegant", "Glamorous", "Minimal"],
        }
    ],
    "casual": [
        {
            "name": "Everyday Polish",
            "requiredGroups": [["t-shirt", "top", "shirt", "kurta"], ["jeans", "trousers"]],
            "optionalGroups": [["footwear"], ["handbag", "backpack"], ["watch"]],
            "defaultAccessorySuggestions": ["footwear", "handbag", "watch"],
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
    slug = canonical_slug(value)
    return {
        "formal-shoes": "footwear",
        "formal-shoe": "footwear",
        "formal-flats": "footwear",
        "formal-flat": "footwear",
        "block-heels": "footwear",
        "block-heel": "footwear",
        "casual-shoes": "footwear",
        "casual-shoe": "footwear",
        "sandals": "footwear",
        "sandal": "footwear",
        "sneakers": "footwear",
        "sneaker": "footwear",
    }.get(slug, slug)


def canonical_colour_family(value: str | None) -> str:
    return canonical_slug(value)


def display_occasion(slug: str) -> str:
    return DISPLAY_BY_OCCASION_SLUG.get(slug, slug.replace("-", " ").title())


def display_category(slug: str) -> str:
    return DISPLAY_BY_CATEGORY_SLUG.get(slug, slug.replace("-", " ").title())
