from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]
SEED_DIR = ROOT_DIR / "seed"
BACKEND_DATA_DIR = ROOT_DIR / "backend" / "data"
PRODUCTS_PATH = SEED_DIR / "products.json"
INVENTORY_PATH = SEED_DIR / "inventory.json"
REVIEWS_PATH = SEED_DIR / "reviews.json"
OCCASIONS_PATH = SEED_DIR / "occasions.json"
BACKEND_MANIFEST_PATH = BACKEND_DATA_DIR / "cloudinary-image-manifest.json"
SEED_MANIFEST_PATH = SEED_DIR / "image-manifest.json"
IMAGE_DIR = SEED_DIR / "images"
TIMESTAMP = "2026-07-28T00:00:00Z"
SUPPORTED_IMAGE_SUFFIXES = [".jpg", ".jpeg", ".png", ".webp"]


@dataclass(frozen=True)
class ProductSpec:
    product_id: str
    category: str
    colour: str
    gender: str
    occasion_name: str
    occasion_slug: str


OCCASION_DESCRIPTIONS = {
    "fest": "Campus-ready looks with confident colour, movement, and playful polish.",
    "vacation": "Easy, breathable styling for travel days, brunches, and sunsets.",
    "date-night": "Dressed-up evening looks with texture, confidence, and glow.",
    "casual": "Balanced everyday looks for shopping plans, cafe hops, and quick outings.",
}

OCCASION_THEMES = {
    "fest": {
        "gradientStart": "#FF6B6B",
        "gradientEnd": "#A044FF",
        "accentColour": "#FFE3F1",
        "styleKeywords": ["Trendy", "Playful", "Confident"],
        "formalityLevel": "medium",
        "supportedCategories": [
            "Graphic T-Shirts",
            "Trendy Tops",
            "Skirts",
            "Jeans",
            "Casual Dresses",
            "Purses",
            "Chains",
            "Earrings",
            "Sandals",
            "Casual Shirts",
            "Casual Shoes",
            "Sunglasses",
        ],
        "suggestedAccessoryTypes": [
            "Purses",
            "Chains",
            "Earrings",
            "Sandals",
            "Casual Shoes",
            "Sunglasses",
        ],
        "outfitTemplates": [
            {
                "name": "Campus Fest Pop",
                "requiredGroups": [["t-shirt", "top", "shirt", "dress"], ["skirt", "jeans"]],
                "optionalGroups": [["handbag"], ["jewellery"], ["footwear"], ["sunglasses"]],
                "defaultAccessorySuggestions": ["jewellery", "footwear", "sunglasses"],
                "neutralColours": ["Black", "White", "Blue"],
                "styleKeywords": ["Trendy", "Playful", "Confident"],
            }
        ],
    },
    "vacation": {
        "gradientStart": "#FFB347",
        "gradientEnd": "#FF6F61",
        "accentColour": "#FFF0D9",
        "styleKeywords": ["Comfortable", "Relaxed", "Sunny"],
        "formalityLevel": "low",
        "supportedCategories": [
            "T-Shirts",
            "Casual Tops",
            "Shorts",
            "Casual Trousers",
            "Summer Dresses",
            "Sandals",
            "Sunglasses",
            "Trolley Bags",
            "Casual Shirts",
            "Casual Shoes",
        ],
        "suggestedAccessoryTypes": [
            "Sandals",
            "Casual Shoes",
            "Sunglasses",
            "Trolley Bags",
        ],
        "outfitTemplates": [
            {
                "name": "Travel Day Ease",
                "requiredGroups": [["t-shirt", "top", "shirt", "dress"], ["shorts", "trousers"]],
                "optionalGroups": [["footwear"], ["sunglasses"], ["trolley-bag"]],
                "defaultAccessorySuggestions": ["footwear", "sunglasses", "trolley-bag"],
                "neutralColours": ["White", "Blue", "Grey"],
                "styleKeywords": ["Comfortable", "Relaxed", "Sunny"],
            }
        ],
    },
    "date-night": {
        "gradientStart": "#C31432",
        "gradientEnd": "#240B36",
        "accentColour": "#F7D5E1",
        "styleKeywords": ["Elegant", "Glamorous", "Evening"],
        "formalityLevel": "semi-formal",
        "supportedCategories": [
            "Dresses",
            "Stylish Tops",
            "Skirts",
            "Trousers",
            "Heels",
            "Purses",
            "Necklaces",
            "Earrings",
            "Casual Shirts",
            "Blazers",
            "Jeans",
            "Casual Shoes",
            "Watches",
            "Chains",
        ],
        "suggestedAccessoryTypes": [
            "Heels",
            "Casual Shoes",
            "Purses",
            "Necklaces",
            "Earrings",
            "Watches",
            "Chains",
        ],
        "outfitTemplates": [
            {
                "name": "Evening Glow",
                "requiredGroups": [["dress", "top", "shirt"], ["skirt", "trousers", "jeans"]],
                "optionalGroups": [["jacket"], ["footwear"], ["handbag"], ["jewellery"], ["watch"]],
                "defaultAccessorySuggestions": ["handbag", "jewellery", "footwear"],
                "neutralColours": ["Black", "Red", "Blue"],
                "styleKeywords": ["Elegant", "Glamorous", "Evening"],
            }
        ],
    },
    "casual": {
        "gradientStart": "#FF9966",
        "gradientEnd": "#FF5E62",
        "accentColour": "#FFE4D8",
        "styleKeywords": ["Comfortable", "Relaxed", "Everyday"],
        "formalityLevel": "low",
        "supportedCategories": [
            "T-Shirts",
            "Casual Tops",
            "Kurtas",
            "Jeans",
            "Casual Trousers",
            "Sneakers",
            "Handbags",
            "Watches",
            "Casual Shirts",
            "Backpacks",
        ],
        "suggestedAccessoryTypes": ["Sneakers", "Handbags", "Watches", "Backpacks"],
        "outfitTemplates": [
            {
                "name": "Everyday Polish",
                "requiredGroups": [["t-shirt", "top", "shirt", "kurta"], ["jeans", "trousers"]],
                "optionalGroups": [["footwear"], ["handbag", "backpack"], ["watch"]],
                "defaultAccessorySuggestions": ["footwear", "watch", "backpack"],
                "neutralColours": ["Black", "White", "Blue"],
                "styleKeywords": ["Comfortable", "Relaxed", "Everyday"],
            }
        ],
    },
}

COLOUR_FAMILY_BY_COLOUR = {
    "Black": "Black",
    "White": "White",
    "Red": "Red",
    "Blue": "Blue",
    "Green": "Green",
    "Grey": "Grey",
    "Gold": "Gold",
    "Silver": "Silver",
    "Brown": "Earthy",
}

SKU_COLOUR_CODE = {
    "Black": "BLK",
    "White": "WHT",
    "Red": "RED",
    "Blue": "BLU",
    "Green": "GRN",
    "Grey": "GRY",
    "Gold": "GLD",
    "Silver": "SLV",
    "Brown": "BRN",
}

APPAREL_SIZES = ["XS", "S", "M", "L", "XL"]
WOMEN_FOOTWEAR_SIZES = ["5", "6", "7", "8", "9"]
MEN_FOOTWEAR_SIZES = ["6", "7", "8", "9", "10"]
ONE_SIZE = ["ONE_SIZE"]

WAREHOUSES = [
    ("Delhi Wedding Warehouse", "Delhi"),
    ("Mumbai Occasion Hub", "Mumbai"),
    ("Bengaluru Celebration Store", "Bengaluru"),
    ("Pune Festive Fulfilment", "Pune"),
]

BRANDS_BY_CATEGORY = {
    "Graphic T-Shirts": ["Roadster", "Bewakoof", "HRX", "Campus Sutra"],
    "T-Shirts": ["Roadster", "Puma", "U.S. Polo Assn.", "Here&Now"],
    "Trendy Tops": ["SASSAFRAS", "Tokyo Talkies", "Mast & Harbour", "Kook N Keech"],
    "Casual Tops": ["DressBerry", "Tokyo Talkies", "Mast & Harbour", "SASSAFRAS"],
    "Stylish Tops": ["all about you", "SASSAFRAS", "MANGO", "Mast & Harbour"],
    "Casual Shirts": ["Roadster", "Highlander", "Campus Sutra", "The Indian Garage Co"],
    "Kurtas": ["Libas", "Aurelia", "Anouk", "House of Pataudi"],
    "Skirts": ["DressBerry", "MANGO", "all about you", "Tokyo Talkies"],
    "Jeans": ["Levis", "Roadster", "Pepe Jeans", "Lee Cooper"],
    "Shorts": ["Roadster", "Puma", "HIGHLANDER", "Mast & Harbour"],
    "Trousers": ["MANGO", "Van Heusen", "Roadster", "HIGHLANDER"],
    "Casual Trousers": ["Roadster", "Mast & Harbour", "Pepe Jeans", "WROGN"],
    "Casual Dresses": ["DressBerry", "Mast & Harbour", "SASSAFRAS", "Tokyo Talkies"],
    "Summer Dresses": ["DressBerry", "MANGO", "all about you", "SASSAFRAS"],
    "Dresses": ["MANGO", "all about you", "SASSAFRAS", "FOREVER NEW"],
    "Blazers": ["Van Heusen", "Allen Solly", "MANGO Man", "H&M"],
    "Sandals": ["Metro", "Mochi", "Lavie", "Catwalk"],
    "Casual Shoes": ["Red Tape", "Roadster", "Puma", "U.S. Polo Assn."],
    "Sneakers": ["Puma", "Roadster", "HRX", "Red Tape"],
    "Heels": ["Mochi", "Metro", "Catwalk", "DressBerry"],
    "Purses": ["Lavie", "Baggit", "Caprese", "Allen Solly"],
    "Handbags": ["Lavie", "Caprese", "Allen Solly", "Baggit"],
    "Backpacks": ["Wildcraft", "American Tourister", "Skybags", "Puma"],
    "Trolley Bags": ["Safari", "Skybags", "American Tourister", "VIP"],
    "Chains": ["Accessorize", "Zaveri Pearls", "Pipa Bella", "Yellow Chimes"],
    "Necklaces": ["Accessorize", "Zaveri Pearls", "Pipa Bella", "Yellow Chimes"],
    "Earrings": ["Accessorize", "Zaveri Pearls", "Pipa Bella", "Yellow Chimes"],
    "Watches": ["Timex", "Fossil", "Casio", "Titan"],
    "Sunglasses": ["Fastrack", "IDEE", "Roadster", "Puma"],
}

SUBCATEGORY_BY_CATEGORY = {
    "Graphic T-Shirts": "Graphic Tees",
    "T-Shirts": "Casual T-Shirts",
    "Trendy Tops": "Statement Tops",
    "Casual Tops": "Everyday Tops",
    "Stylish Tops": "Evening Tops",
    "Casual Shirts": "Casual Shirts",
    "Kurtas": "Everyday Kurtas",
    "Skirts": "Skirts",
    "Jeans": "Jeans",
    "Shorts": "Shorts",
    "Trousers": "Trousers",
    "Casual Trousers": "Casual Trousers",
    "Casual Dresses": "Casual Dresses",
    "Summer Dresses": "Summer Dresses",
    "Dresses": "Dresses",
    "Blazers": "Blazers",
    "Sandals": "Sandals",
    "Casual Shoes": "Casual Shoes",
    "Sneakers": "Sneakers",
    "Heels": "Heels",
    "Purses": "Purses",
    "Handbags": "Handbags",
    "Backpacks": "Backpacks",
    "Trolley Bags": "Trolley Bags",
    "Chains": "Chains",
    "Necklaces": "Necklaces",
    "Earrings": "Earrings",
    "Watches": "Watches",
    "Sunglasses": "Sunglasses",
}

PRODUCT_LABEL_BY_CATEGORY = {
    "Graphic T-Shirts": "Graphic Tee",
    "T-Shirts": "T-Shirt",
    "Trendy Tops": "Top",
    "Casual Tops": "Top",
    "Stylish Tops": "Top",
    "Casual Shirts": "Shirt",
    "Kurtas": "Kurta",
    "Skirts": "Skirt",
    "Jeans": "Jeans",
    "Shorts": "Shorts",
    "Trousers": "Trouser",
    "Casual Trousers": "Casual Trouser",
    "Casual Dresses": "Dress",
    "Summer Dresses": "Dress",
    "Dresses": "Dress",
    "Blazers": "Blazer",
    "Sandals": "Sandals",
    "Casual Shoes": "Shoes",
    "Sneakers": "Sneakers",
    "Heels": "Heels",
    "Purses": "Purse",
    "Handbags": "Handbag",
    "Backpacks": "Backpack",
    "Trolley Bags": "Trolley Bag",
    "Chains": "Chain",
    "Necklaces": "Necklace",
    "Earrings": "Earrings",
    "Watches": "Watch",
    "Sunglasses": "Sunglasses",
}

STYLE_BY_CATEGORY = {
    "Graphic T-Shirts": ["trendy", "casual", "playful"],
    "T-Shirts": ["casual", "relaxed", "comfortable"],
    "Trendy Tops": ["trendy", "confident", "campus"],
    "Casual Tops": ["casual", "easy", "comfortable"],
    "Stylish Tops": ["elegant", "going-out", "polished"],
    "Casual Shirts": ["casual", "smart", "versatile"],
    "Kurtas": ["relaxed", "traditional", "everyday"],
    "Skirts": ["playful", "versatile", "campus"],
    "Jeans": ["versatile", "casual", "classic"],
    "Shorts": ["relaxed", "travel", "comfortable"],
    "Trousers": ["polished", "versatile", "smart"],
    "Casual Trousers": ["relaxed", "smart", "easy"],
    "Casual Dresses": ["playful", "campus", "easy"],
    "Summer Dresses": ["airy", "travel", "easy"],
    "Dresses": ["elegant", "evening", "confident"],
    "Blazers": ["polished", "layered", "sharp"],
    "Sandals": ["light", "comfortable", "travel"],
    "Casual Shoes": ["versatile", "comfortable", "smart"],
    "Sneakers": ["comfortable", "everyday", "active"],
    "Heels": ["elegant", "elevated", "evening"],
    "Purses": ["compact", "stylish", "occasion-ready"],
    "Handbags": ["practical", "everyday", "polished"],
    "Backpacks": ["practical", "commute", "casual"],
    "Trolley Bags": ["travel", "practical", "durable"],
    "Chains": ["layered", "statement", "polished"],
    "Necklaces": ["elegant", "refined", "evening"],
    "Earrings": ["polished", "lightweight", "occasion-ready"],
    "Watches": ["polished", "practical", "timeless"],
    "Sunglasses": ["travel", "sun-ready", "cool"],
}

MATERIALS_BY_CATEGORY = {
    "Graphic T-Shirts": ["Cotton Jersey", "Rib Knit"],
    "T-Shirts": ["Cotton", "Single Jersey"],
    "Trendy Tops": ["Rayon", "Poly Blend"],
    "Casual Tops": ["Cotton Blend", "Viscose"],
    "Stylish Tops": ["Satin", "Poly Crepe"],
    "Casual Shirts": ["Cotton", "Cotton Blend"],
    "Kurtas": ["Cotton", "Viscose Rayon"],
    "Skirts": ["Denim", "Cotton Blend"],
    "Jeans": ["Denim", "Cotton Blend"],
    "Shorts": ["Cotton Twill", "Denim"],
    "Trousers": ["Poly Viscose", "Cotton Blend"],
    "Casual Trousers": ["Cotton Twill", "Linen Blend"],
    "Casual Dresses": ["Cotton Blend", "Rayon"],
    "Summer Dresses": ["Rayon", "Cotton"],
    "Dresses": ["Satin", "Poly Blend"],
    "Blazers": ["Poly Viscose", "Rayon Blend"],
    "Sandals": ["PU", "Synthetic Upper"],
    "Casual Shoes": ["Canvas", "Synthetic Leather"],
    "Sneakers": ["Mesh", "Synthetic"],
    "Heels": ["PU", "Synthetic Leather"],
    "Purses": ["Faux Leather", "Textured PU"],
    "Handbags": ["Faux Leather", "Textured PU"],
    "Backpacks": ["Polyester", "Nylon"],
    "Trolley Bags": ["Polycarbonate", "ABS"],
    "Chains": ["Alloy", "Plated Metal"],
    "Necklaces": ["Alloy", "Plated Metal"],
    "Earrings": ["Alloy", "Plated Metal"],
    "Watches": ["Metal", "Synthetic Strap"],
    "Sunglasses": ["Polycarbonate", "Metal Frame"],
}

PATTERNS_BY_CATEGORY = {
    "Graphic T-Shirts": ["Graphic"],
    "T-Shirts": ["Solid"],
    "Trendy Tops": ["Solid"],
    "Casual Tops": ["Solid"],
    "Stylish Tops": ["Solid"],
    "Casual Shirts": ["Solid"],
    "Kurtas": ["Solid"],
    "Skirts": ["Solid"],
    "Jeans": ["Solid"],
    "Shorts": ["Solid"],
    "Trousers": ["Solid"],
    "Casual Trousers": ["Solid"],
    "Casual Dresses": ["Solid"],
    "Summer Dresses": ["Solid"],
    "Dresses": ["Solid"],
    "Blazers": ["Solid"],
    "Sandals": ["Solid"],
    "Casual Shoes": ["Solid"],
    "Sneakers": ["Solid"],
    "Heels": ["Solid"],
    "Purses": ["Solid"],
    "Handbags": ["Solid"],
    "Backpacks": ["Solid"],
    "Trolley Bags": ["Solid"],
    "Chains": ["Polished"],
    "Necklaces": ["Polished"],
    "Earrings": ["Polished"],
    "Watches": ["Solid"],
    "Sunglasses": ["Tinted"],
}

FORMALITY_BY_OCCASION = {
    "fest": "medium",
    "vacation": "low",
    "date-night": "semi-formal",
    "casual": "low",
}

PRICE_BY_CATEGORY = {
    "Graphic T-Shirts": (1299, 899),
    "T-Shirts": (1199, 799),
    "Trendy Tops": (1699, 1199),
    "Casual Tops": (1499, 1049),
    "Stylish Tops": (1999, 1399),
    "Casual Shirts": (1899, 1349),
    "Kurtas": (2099, 1499),
    "Skirts": (1799, 1249),
    "Jeans": (2499, 1799),
    "Shorts": (1599, 1099),
    "Trousers": (2299, 1599),
    "Casual Trousers": (1999, 1399),
    "Casual Dresses": (2399, 1699),
    "Summer Dresses": (2599, 1849),
    "Dresses": (2899, 2099),
    "Blazers": (4499, 3299),
    "Sandals": (1899, 1299),
    "Casual Shoes": (2499, 1749),
    "Sneakers": (2799, 1999),
    "Heels": (2399, 1699),
    "Purses": (1699, 1199),
    "Handbags": (1899, 1349),
    "Backpacks": (2199, 1549),
    "Trolley Bags": (6499, 4699),
    "Chains": (999, 699),
    "Necklaces": (1199, 849),
    "Earrings": (899, 649),
    "Watches": (2999, 2199),
    "Sunglasses": (1499, 1049),
}

OCCASION_SEQUENCE = [
    ("fest", "College Fest", "Women", [
        ("129", "Graphic T-Shirts", "Black"),
        ("130", "Graphic T-Shirts", "White"),
        ("131", "Graphic T-Shirts", "Red"),
        ("132", "Graphic T-Shirts", "Blue"),
        ("133", "Trendy Tops", "Black"),
        ("134", "Trendy Tops", "White"),
        ("135", "Trendy Tops", "Red"),
        ("136", "Trendy Tops", "Green"),
        ("137", "Skirts", "Black"),
        ("138", "Skirts", "White"),
        ("139", "Skirts", "Blue"),
        ("140", "Skirts", "Red"),
        ("141", "Jeans", "Black"),
        ("142", "Jeans", "Blue"),
        ("143", "Jeans", "White"),
        ("144", "Jeans", "Grey"),
        ("145", "Casual Dresses", "Black"),
        ("146", "Casual Dresses", "White"),
        ("147", "Casual Dresses", "Red"),
        ("148", "Casual Dresses", "Blue"),
        ("149", "Purses", "Black"),
        ("150", "Purses", "White"),
        ("151", "Purses", "Red"),
        ("152", "Purses", "Blue"),
        ("153", "Chains", "Gold"),
        ("154", "Chains", "Silver"),
        ("155", "Chains", "Black"),
        ("156", "Chains", "White"),
        ("157", "Earrings", "Gold"),
        ("158", "Earrings", "Silver"),
        ("159", "Earrings", "Black"),
        ("160", "Earrings", "White"),
        ("161", "Sandals", "Black"),
        ("162", "Sandals", "White"),
        ("163", "Sandals", "Red"),
        ("164", "Sandals", "Blue"),
    ]),
    ("fest", "College Fest", "Men", [
        ("165", "Graphic T-Shirts", "Black"),
        ("166", "Graphic T-Shirts", "White"),
        ("167", "Graphic T-Shirts", "Red"),
        ("168", "Graphic T-Shirts", "Blue"),
        ("169", "Casual Shirts", "Black"),
        ("170", "Casual Shirts", "White"),
        ("171", "Casual Shirts", "Red"),
        ("172", "Casual Shirts", "Blue"),
        ("173", "Jeans", "Black"),
        ("174", "Jeans", "Blue"),
        ("175", "Jeans", "White"),
        ("176", "Jeans", "Grey"),
        ("177", "Casual Shoes", "Black"),
        ("178", "Casual Shoes", "White"),
        ("179", "Casual Shoes", "Red"),
        ("180", "Casual Shoes", "Blue"),
        ("181", "Chains", "Gold"),
        ("182", "Chains", "Silver"),
        ("183", "Chains", "Black"),
        ("184", "Chains", "White"),
        ("185", "Sunglasses", "Black"),
        ("186", "Sunglasses", "White"),
        ("187", "Sunglasses", "Red"),
        ("188", "Sunglasses", "Blue"),
    ]),
    ("vacation", "Vacation", "Women", [
        ("189", "T-Shirts", "Black"),
        ("190", "T-Shirts", "White"),
        ("191", "T-Shirts", "Red"),
        ("192", "T-Shirts", "Blue"),
        ("193", "Casual Tops", "Black"),
        ("194", "Casual Tops", "White"),
        ("195", "Casual Tops", "Red"),
        ("196", "Casual Tops", "Green"),
        ("197", "Shorts", "Black"),
        ("198", "Shorts", "White"),
        ("199", "Shorts", "Blue"),
        ("200", "Shorts", "Green"),
        ("201", "Casual Trousers", "Black"),
        ("202", "Casual Trousers", "White"),
        ("203", "Casual Trousers", "Blue"),
        ("204", "Casual Trousers", "Grey"),
        ("205", "Summer Dresses", "Black"),
        ("206", "Summer Dresses", "White"),
        ("207", "Summer Dresses", "Red"),
        ("208", "Summer Dresses", "Blue"),
        ("209", "Sandals", "Black"),
        ("210", "Sandals", "White"),
        ("211", "Sandals", "Red"),
        ("212", "Sandals", "Blue"),
        ("213", "Sunglasses", "Black"),
        ("214", "Sunglasses", "White"),
        ("215", "Sunglasses", "Red"),
        ("216", "Sunglasses", "Blue"),
        ("217", "Trolley Bags", "Black"),
        ("218", "Trolley Bags", "White"),
        ("219", "Trolley Bags", "Red"),
        ("220", "Trolley Bags", "Blue"),
    ]),
    ("vacation", "Vacation", "Men", [
        ("221", "T-Shirts", "Black"),
        ("222", "T-Shirts", "White"),
        ("223", "T-Shirts", "Red"),
        ("224", "T-Shirts", "Blue"),
        ("225", "Casual Shirts", "Black"),
        ("226", "Casual Shirts", "White"),
        ("227", "Casual Shirts", "Red"),
        ("228", "Casual Shirts", "Blue"),
        ("229", "Shorts", "Black"),
        ("230", "Shorts", "White"),
        ("231", "Shorts", "Blue"),
        ("232", "Shorts", "Green"),
        ("233", "Casual Trousers", "Black"),
        ("234", "Casual Trousers", "White"),
        ("235", "Casual Trousers", "Blue"),
        ("236", "Casual Trousers", "Grey"),
        ("237", "Casual Shoes", "Black"),
        ("238", "Casual Shoes", "White"),
        ("239", "Casual Shoes", "Red"),
        ("240", "Casual Shoes", "Blue"),
        ("241", "Sunglasses", "Black"),
        ("242", "Sunglasses", "White"),
        ("243", "Sunglasses", "Red"),
        ("244", "Sunglasses", "Blue"),
        ("245", "Trolley Bags", "Black"),
        ("246", "Trolley Bags", "White"),
        ("247", "Trolley Bags", "Red"),
        ("248", "Trolley Bags", "Blue"),
    ]),
    ("date-night", "Date Night", "Women", [
        ("249", "Dresses", "Black"),
        ("250", "Dresses", "White"),
        ("251", "Dresses", "Red"),
        ("252", "Dresses", "Blue"),
        ("253", "Stylish Tops", "Black"),
        ("254", "Stylish Tops", "White"),
        ("255", "Stylish Tops", "Red"),
        ("256", "Stylish Tops", "Blue"),
        ("257", "Skirts", "Black"),
        ("258", "Skirts", "White"),
        ("259", "Skirts", "Red"),
        ("260", "Skirts", "Blue"),
        ("261", "Trousers", "Black"),
        ("262", "Trousers", "White"),
        ("263", "Trousers", "Red"),
        ("264", "Trousers", "Blue"),
        ("265", "Heels", "Black"),
        ("266", "Heels", "White"),
        ("267", "Heels", "Red"),
        ("268", "Heels", "Blue"),
        ("269", "Purses", "Black"),
        ("270", "Purses", "White"),
        ("271", "Purses", "Red"),
        ("272", "Purses", "Blue"),
        ("273", "Necklaces", "Gold"),
        ("274", "Necklaces", "Silver"),
        ("275", "Necklaces", "Black"),
        ("276", "Necklaces", "White"),
        ("277", "Earrings", "Gold"),
        ("278", "Earrings", "Silver"),
        ("279", "Earrings", "Black"),
        ("280", "Earrings", "White"),
    ]),
    ("date-night", "Date Night", "Men", [
        ("281", "Casual Shirts", "Black"),
        ("282", "Casual Shirts", "White"),
        ("283", "Casual Shirts", "Red"),
        ("284", "Casual Shirts", "Blue"),
        ("285", "Blazers", "Black"),
        ("286", "Blazers", "White"),
        ("287", "Blazers", "Red"),
        ("288", "Blazers", "Blue"),
        ("289", "Trousers", "Black"),
        ("290", "Trousers", "White"),
        ("291", "Trousers", "Grey"),
        ("292", "Trousers", "Blue"),
        ("293", "Jeans", "Black"),
        ("294", "Jeans", "White"),
        ("295", "Jeans", "Grey"),
        ("296", "Jeans", "Blue"),
        ("297", "Casual Shoes", "Black"),
        ("298", "Casual Shoes", "White"),
        ("299", "Casual Shoes", "Brown"),
        ("300", "Casual Shoes", "Blue"),
        ("301", "Watches", "Black"),
        ("302", "Watches", "Silver"),
        ("303", "Watches", "Brown"),
        ("304", "Watches", "Blue"),
        ("305", "Chains", "Gold"),
        ("306", "Chains", "Silver"),
        ("307", "Chains", "Black"),
        ("308", "Chains", "White"),
    ]),
    ("casual", "Casual", "Women", [
        ("309", "T-Shirts", "Black"),
        ("310", "T-Shirts", "White"),
        ("311", "T-Shirts", "Red"),
        ("312", "T-Shirts", "Blue"),
        ("313", "Casual Tops", "Black"),
        ("314", "Casual Tops", "White"),
        ("315", "Casual Tops", "Red"),
        ("316", "Casual Tops", "Green"),
        ("317", "Kurtas", "Black"),
        ("318", "Kurtas", "White"),
        ("319", "Kurtas", "Red"),
        ("320", "Kurtas", "Blue"),
        ("321", "Jeans", "Black"),
        ("322", "Jeans", "White"),
        ("323", "Jeans", "Grey"),
        ("324", "Jeans", "Blue"),
        ("325", "Casual Trousers", "Black"),
        ("326", "Casual Trousers", "White"),
        ("327", "Casual Trousers", "Grey"),
        ("328", "Casual Trousers", "Blue"),
        ("329", "Sneakers", "Black"),
        ("330", "Sneakers", "White"),
        ("331", "Sneakers", "Red"),
        ("332", "Sneakers", "Blue"),
        ("333", "Handbags", "Black"),
        ("334", "Handbags", "White"),
        ("335", "Handbags", "Red"),
        ("336", "Handbags", "Blue"),
        ("337", "Watches", "Black"),
        ("338", "Watches", "Silver"),
        ("339", "Watches", "Brown"),
        ("340", "Watches", "Blue"),
    ]),
    ("casual", "Casual", "Men", [
        ("341", "T-Shirts", "Black"),
        ("342", "T-Shirts", "White"),
        ("343", "T-Shirts", "Red"),
        ("344", "T-Shirts", "Blue"),
        ("345", "Casual Shirts", "Black"),
        ("346", "Casual Shirts", "White"),
        ("347", "Casual Shirts", "Red"),
        ("348", "Casual Shirts", "Blue"),
        ("349", "Kurtas", "Black"),
        ("350", "Kurtas", "White"),
        ("351", "Kurtas", "Red"),
        ("352", "Kurtas", "Blue"),
        ("353", "Jeans", "Black"),
        ("354", "Jeans", "White"),
        ("355", "Jeans", "Grey"),
        ("356", "Jeans", "Blue"),
        ("357", "Casual Trousers", "Black"),
        ("358", "Casual Trousers", "White"),
        ("359", "Casual Trousers", "Grey"),
        ("360", "Casual Trousers", "Blue"),
        ("361", "Sneakers", "Black"),
        ("362", "Sneakers", "White"),
        ("363", "Sneakers", "Red"),
        ("364", "Sneakers", "Blue"),
        ("365", "Backpacks", "Black"),
        ("366", "Backpacks", "White"),
        ("367", "Backpacks", "Red"),
        ("368", "Backpacks", "Blue"),
    ]),
]


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def occasion_display_label(slug: str) -> str:
    if slug == "fest":
        return "College Fest"
    if slug == "date-night":
        return "Date Night"
    return slug.replace("-", " ").title()


def build_specs() -> list[ProductSpec]:
    specs: list[ProductSpec] = []
    for occasion_slug, occasion_name, gender, items in OCCASION_SEQUENCE:
        for product_number, category, colour in items:
            specs.append(
                ProductSpec(
                    product_id=f"prod-{product_number}",
                    category=category,
                    colour=colour,
                    gender=gender,
                    occasion_name=occasion_name,
                    occasion_slug=occasion_slug,
                )
            )
    return specs


def brand_for_spec(spec: ProductSpec) -> str:
    options = BRANDS_BY_CATEGORY[spec.category]
    index = int(spec.product_id.split("-")[1]) % len(options)
    return options[index]


def descriptor_for_spec(spec: ProductSpec) -> str:
    occasion_word = {
        "fest": ["Graphic", "Campus", "Street"],
        "vacation": ["Resort", "Travel", "Breeze"],
        "date-night": ["Evening", "After Dark", "City Lights"],
        "casual": ["Everyday", "Weekend", "Off Duty"],
    }[spec.occasion_slug]
    colour_word = spec.colour
    index = int(spec.product_id.split("-")[1]) % len(occasion_word)
    return f"{colour_word} {occasion_word[index]}"


def product_name(spec: ProductSpec) -> str:
    base = descriptor_for_spec(spec)
    brand = brand_for_spec(spec)
    gender_prefix = "Woman" if spec.gender == "Women" and spec.category in {"Casual Shirts", "Blazers"} else ""
    parts = [brand]
    if gender_prefix:
        parts.append(gender_prefix)
    parts.extend([base, PRODUCT_LABEL_BY_CATEGORY[spec.category]])
    return " ".join(part for part in parts if part)


def product_slug(spec: ProductSpec) -> str:
    return slugify(
        f"{brand_for_spec(spec)} {spec.colour} {spec.category} {spec.gender} {occasion_display_label(spec.occasion_slug)}"
    )


def sizes_for_spec(spec: ProductSpec) -> list[str]:
    if spec.category in {
        "Purses",
        "Handbags",
        "Backpacks",
        "Trolley Bags",
        "Chains",
        "Necklaces",
        "Earrings",
        "Watches",
        "Sunglasses",
    }:
        return ONE_SIZE
    if spec.category in {"Sandals", "Casual Shoes", "Sneakers", "Heels"}:
        return WOMEN_FOOTWEAR_SIZES if spec.gender == "Women" else MEN_FOOTWEAR_SIZES
    return APPAREL_SIZES


def colour_family(colour: str) -> str:
    return COLOUR_FAMILY_BY_COLOUR[colour]


def variants_for_spec(spec: ProductSpec) -> list[dict]:
    colour_code = SKU_COLOUR_CODE[spec.colour]
    variants = []
    for size in sizes_for_spec(spec):
        size_code = "ONE" if size == "ONE_SIZE" else size
        variants.append(
            {
                "sku": f"{spec.product_id.upper()}-{colour_code}-{size_code}",
                "colour": spec.colour,
                "colourFamily": colour_family(spec.colour),
                "size": size,
                "additionalPrice": 0,
                "isActive": True,
            }
        )
    return variants


def image_filename_for_product(product_id: str) -> str:
    matches = [
        path.name
        for path in IMAGE_DIR.iterdir()
        if path.is_file()
        and path.name.lower().startswith(f"{product_id.lower()}-main")
        and path.suffix.lower() in SUPPORTED_IMAGE_SUFFIXES
    ]
    preferred = sorted(matches, key=lambda name: (Path(name).suffix.lower() != ".jpg", name.lower()))
    return preferred[0] if preferred else ""


def image_payload(spec: ProductSpec, name: str) -> dict:
    return {
        "url": "",
        "publicId": f"{spec.product_id}-main",
        "alt": name,
        "isPrimary": True,
        "imageStatus": "pending",
        "width": None,
        "height": None,
        "format": None,
        "optimizedUrls": None,
        "thumbnailUrl": "",
        "cardUrl": "",
        "detailUrl": "",
    }


def price_for_spec(spec: ProductSpec) -> tuple[int, int]:
    original, discounted = PRICE_BY_CATEGORY[spec.category]
    adjustment = (int(spec.product_id.split("-")[1]) % 3) * 100
    if spec.category in {"Trolley Bags", "Blazers", "Dresses"}:
        adjustment += 200
    return original + adjustment, discounted + adjustment


def description_for_spec(spec: ProductSpec) -> str:
    mood = {
        "fest": "stand out through long campus hours",
        "vacation": "stay easy from airport to sunset",
        "date-night": "feel polished for dinner and after-hours plans",
        "casual": "move easily through everyday plans",
    }[spec.occasion_slug]
    function = {
        "Graphic T-Shirts": "soft jersey feel and statement graphics",
        "T-Shirts": "easy everyday comfort and breathable knit",
        "Trendy Tops": "clean structure with a playful finish",
        "Casual Tops": "light drape and all-day comfort",
        "Stylish Tops": "dressy texture with an evening-ready silhouette",
        "Casual Shirts": "smart-casual structure with a relaxed hand feel",
        "Kurtas": "easy ethnic styling with breathable comfort",
        "Skirts": "movement-friendly shape and simple styling",
        "Jeans": "dependable structure with everyday versatility",
        "Shorts": "travel-friendly comfort and light movement",
        "Trousers": "sleek structure with clean lines",
        "Casual Trousers": "comfort-led tailoring with everyday ease",
        "Casual Dresses": "single-piece convenience with playful polish",
        "Summer Dresses": "airy drape with holiday-ready ease",
        "Dresses": "confident single-piece dressing with a refined finish",
        "Blazers": "light layering without losing structure",
        "Sandals": "lightweight comfort and a stable step",
        "Casual Shoes": "all-day support with easy styling",
        "Sneakers": "everyday cushioning and flexible wear",
        "Heels": "elevated finish with wearable balance",
        "Purses": "compact carry with a neat profile",
        "Handbags": "practical storage with polished structure",
        "Backpacks": "hands-free storage with commuter ease",
        "Trolley Bags": "organised packing with smooth rolling support",
        "Chains": "light statement shine without overpowering the look",
        "Necklaces": "refined finish that frames the neckline neatly",
        "Earrings": "lightweight shine that completes the outfit",
        "Watches": "timeless polish with reliable daily wear",
        "Sunglasses": "sun-ready coverage with clean styling",
    }[spec.category]
    return (
        f"This {spec.colour.lower()} {spec.category.lower()} is built to {mood}, with "
        f"{function}. It anchors {spec.occasion_name.lower()} styling without feeling overdone."
    )


def care_instructions_for_spec(spec: ProductSpec) -> list[str]:
    if spec.category in {"Chains", "Necklaces", "Earrings", "Watches", "Sunglasses"}:
        return ["Wipe with a soft dry cloth", "Store away from moisture"]
    if spec.category in {"Purses", "Handbags", "Backpacks", "Trolley Bags"}:
        return ["Spot clean only", "Store stuffed to retain shape"]
    if spec.category in {"Sandals", "Casual Shoes", "Sneakers", "Heels"}:
        return ["Wipe clean after wear", "Air dry away from direct heat"]
    return ["Machine wash cold", "Dry in shade", "Warm iron if required"]


def tags_for_spec(spec: ProductSpec) -> list[str]:
    return [
        slugify(spec.occasion_name),
        slugify(spec.gender),
        slugify(spec.category),
        slugify(spec.colour),
        *STYLE_BY_CATEGORY[spec.category],
    ]


def product_payload(spec: ProductSpec) -> dict:
    name = product_name(spec)
    original_price, discounted_price = price_for_spec(spec)
    return {
        "id": spec.product_id,
        "name": name,
        "slug": product_slug(spec),
        "brand": brand_for_spec(spec),
        "description": description_for_spec(spec),
        "category": spec.category,
        "subcategory": SUBCATEGORY_BY_CATEGORY[spec.category],
        "gender": spec.gender,
        "originalPrice": original_price,
        "discountedPrice": discounted_price,
        "occasions": [spec.occasion_name],
        "occasionSlugs": [spec.occasion_slug],
        "styles": STYLE_BY_CATEGORY[spec.category],
        "formalityLevel": FORMALITY_BY_OCCASION[spec.occasion_slug],
        "patterns": PATTERNS_BY_CATEGORY[spec.category],
        "materials": MATERIALS_BY_CATEGORY[spec.category],
        "colours": [spec.colour],
        "careInstructions": care_instructions_for_spec(spec),
        "variants": variants_for_spec(spec),
        "images": [image_payload(spec, name)],
        "tags": tags_for_spec(spec),
        "averageRating": 0,
        "ratingCount": 0,
        "isActive": True,
        "createdAt": TIMESTAMP,
        "updatedAt": TIMESTAMP,
    }


def inventory_records_for_variant(sku: str, ordinal: int) -> list[dict]:
    count = 1 + (ordinal % 3)
    records: list[dict] = []
    for offset in range(count):
        warehouse, city = WAREHOUSES[(ordinal + offset) % len(WAREHOUSES)]
        records.append(
            {
                "sku": sku,
                "warehouse": warehouse,
                "city": city,
                "quantity": 3 + ((ordinal + offset) % 11),
                "dispatchHours": [12, 24, 36, 48][(ordinal + offset) % 4],
            }
        )
    return records


def review_payload(spec: ProductSpec, index: int) -> dict:
    rating = [5, 4, 3, 4][index % 4]
    title = {
        5: "Worth adding to rotation",
        4: "Looks just like the listing",
        3: "Good overall with a small trade-off",
    }[rating]
    fit_feedback = {
        "Women": "Comfortable through the day with a flattering fit",
        "Men": "Easy fit with enough room for movement",
    }[spec.gender]
    quality_feedback = {
        5: "Finish felt reliable and the material held up well",
        4: "Quality felt solid for the price point",
        3: "Decent finish, though the fabric feel was slightly lighter than expected",
    }[rating]
    comment = {
        "fest": "Worked well for campus plans and still felt photo-ready by evening.",
        "vacation": "Easy to wear through travel, walking, and quick outfit changes.",
        "date-night": "Styled up nicely without feeling too stiff or overdone.",
        "casual": "Easy to repeat through everyday plans and still felt put together.",
    }[spec.occasion_slug]
    colour_accuracy = f"The {spec.colour.lower()} tone matched the product shots closely."
    return {
        "id": f"rev-{spec.product_id.split('-')[1]}-1",
        "productId": spec.product_id,
        "userId": f"user-{((index % 12) + 1):03d}",
        "rating": rating,
        "title": title,
        "comment": comment,
        "fitFeedback": fit_feedback,
        "qualityFeedback": quality_feedback,
        "colourAccuracy": colour_accuracy,
        "images": [],
        "createdAt": TIMESTAMP,
        "updatedAt": TIMESTAMP,
    }


def update_product_ratings(products: list[dict], reviews: list[dict]) -> None:
    ratings_by_product: dict[str, list[int]] = defaultdict(list)
    for review in reviews:
        ratings_by_product[review["productId"]].append(review["rating"])
    for product in products:
        ratings = ratings_by_product.get(product["id"], [])
        if ratings:
            product["ratingCount"] = len(ratings)
            product["averageRating"] = round(sum(ratings) / len(ratings), 2)


def build_manifest_entry(product: dict) -> dict:
    filename = image_filename_for_product(product["id"])
    return {
        "productId": product["id"],
        "productName": product["name"],
        "category": product["category"],
        "expectedFilename": filename,
        "publicId": f"{product['id']}-main",
        "cloudinaryUrl": "",
        "status": "pending",
    }


def update_occasions(existing: list[dict]) -> list[dict]:
    by_id = {occasion["id"]: deepcopy(occasion) for occasion in existing}
    for slug, name in [
        ("fest", "College Fest"),
        ("vacation", "Vacation"),
        ("date-night", "Date Night"),
        ("casual", "Casual"),
    ]:
        occasion_id = f"occasion-{slug}"
        theme = OCCASION_THEMES[slug]
        current = by_id[occasion_id]
        current["name"] = name
        current["slug"] = slug
        current["description"] = OCCASION_DESCRIPTIONS[slug]
        current["gradientStart"] = theme["gradientStart"]
        current["gradientEnd"] = theme["gradientEnd"]
        current["accentColour"] = theme["accentColour"]
        current["supportedCategories"] = theme["supportedCategories"]
        current["suggestedAccessoryTypes"] = theme["suggestedAccessoryTypes"]
        current["styleKeywords"] = theme["styleKeywords"]
        current["outfitTemplates"] = theme["outfitTemplates"]
        current["formalityLevel"] = theme["formalityLevel"]
        current["isActive"] = True
    ordered_ids = [
        "occasion-casual",
        "occasion-date-night",
        "occasion-fest",
        "occasion-interview",
        "occasion-vacation",
        "occasion-wedding",
    ]
    return [by_id[item_id] for item_id in ordered_ids]


def validate_payloads(
    products: list[dict],
    inventory: list[dict],
    reviews: list[dict],
    occasions: list[dict],
    manifest: list[dict],
) -> None:
    product_ids = [product["id"] for product in products]
    expected_ids = [f"prod-{index:03d}" for index in range(1, 369)]
    if product_ids != expected_ids:
        raise ValueError("Product ids are not continuous from prod-001 through prod-368.")

    slugs = [product["slug"] for product in products]
    if len(slugs) != len(set(slugs)):
        raise ValueError("Duplicate product slugs detected.")

    skus = [variant["sku"] for product in products for variant in product["variants"]]
    if len(skus) != len(set(skus)):
        raise ValueError("Duplicate variant SKUs detected.")

    inventory_skus = {record["sku"] for record in inventory}
    missing_inventory = sorted(set(skus) - inventory_skus)
    if missing_inventory:
        raise ValueError(f"Inventory missing for SKUs: {missing_inventory[:5]}")

    if len(inventory) != len({(r["sku"], r["warehouse"], r["city"]) for r in inventory}):
        raise ValueError("Duplicate inventory warehouse assignments detected.")

    review_ids = [review["id"] for review in reviews]
    if len(review_ids) != len(set(review_ids)):
        raise ValueError("Duplicate review ids detected.")

    reviews_by_product = Counter(review["productId"] for review in reviews)
    missing_reviews = [product_id for product_id in expected_ids if reviews_by_product[product_id] < 1]
    if missing_reviews:
        raise ValueError(f"Products without reviews: {missing_reviews[:5]}")

    counts_by_occ_gender = Counter(
        (product["occasionSlugs"][0], product["gender"]) for product in products if int(product["id"].split("-")[1]) >= 129
    )
    expected_counts = Counter((spec.occasion_slug, spec.gender) for spec in build_specs())
    if counts_by_occ_gender != expected_counts:
        raise ValueError(f"Unexpected occasion/gender counts: {counts_by_occ_gender}")

    product_manifest_entries = [entry for entry in manifest if entry["productId"].startswith("prod-")]
    if len(product_manifest_entries) != 368:
        raise ValueError("Product manifest does not contain 368 product entries.")

    occasion_ids = [occasion["id"] for occasion in occasions]
    occasion_slugs = [occasion["slug"] for occasion in occasions]
    if len(occasion_ids) != len(set(occasion_ids)) or len(occasion_slugs) != len(set(occasion_slugs)):
        raise ValueError("Occasion ids or slugs are not unique.")


def main() -> None:
    products = load_json(PRODUCTS_PATH)
    inventory = load_json(INVENTORY_PATH)
    reviews = load_json(REVIEWS_PATH)
    occasions = load_json(OCCASIONS_PATH)
    backend_manifest = load_json(BACKEND_MANIFEST_PATH)

    products = [product for product in products if int(product["id"].split("-")[1]) <= 128]
    existing_inventory_skus = {
        variant["sku"]
        for product in products
        for variant in product.get("variants", [])
    }
    inventory = [record for record in inventory if record["sku"] in existing_inventory_skus]
    reviews = [review for review in reviews if int(review["productId"].split("-")[1]) <= 128]

    specs = build_specs()
    new_products = [product_payload(spec) for spec in specs]
    products.extend(new_products)

    new_inventory: list[dict] = []
    variant_ordinal = 0
    for spec, product in zip(specs, new_products):
        for variant in product["variants"]:
            new_inventory.extend(inventory_records_for_variant(variant["sku"], variant_ordinal))
            variant_ordinal += 1
    inventory.extend(new_inventory)

    new_reviews = [review_payload(spec, index) for index, spec in enumerate(specs)]
    reviews.extend(new_reviews)
    update_product_ratings(products, reviews)

    occasions = update_occasions(occasions)

    backend_manifest = [
        entry
        for entry in backend_manifest
        if not (
            entry["productId"].startswith("prod-")
            and int(entry["productId"].split("-")[1]) >= 129
        )
    ]
    backend_manifest.extend(build_manifest_entry(product) for product in new_products)
    backend_manifest.sort(key=lambda entry: (not entry["productId"].startswith("prod-"), entry["productId"]))

    seed_manifest = [entry for entry in backend_manifest if entry["productId"].startswith("prod-")]

    validate_payloads(products, inventory, reviews, occasions, backend_manifest)

    write_json(PRODUCTS_PATH, products)
    write_json(INVENTORY_PATH, inventory)
    write_json(REVIEWS_PATH, reviews)
    write_json(OCCASIONS_PATH, occasions)
    write_json(BACKEND_MANIFEST_PATH, backend_manifest)
    write_json(SEED_MANIFEST_PATH, seed_manifest)

    new_image_entries = [entry for entry in backend_manifest if entry["productId"].startswith("prod-") and int(entry["productId"].split("-")[1]) >= 129]
    missing_local_images = [entry["productId"] for entry in new_image_entries if not entry["expectedFilename"]]

    print(
        json.dumps(
            {
                "products": len(products),
                "newProducts": len(new_products),
                "inventoryRecords": len(inventory),
                "newInventoryRecords": len(new_inventory),
                "reviews": len(reviews),
                "newReviews": len(new_reviews),
                "occasions": len(occasions),
                "backendManifestEntries": len(backend_manifest),
                "seedManifestEntries": len(seed_manifest),
                "missingLocalImages": missing_local_images,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
