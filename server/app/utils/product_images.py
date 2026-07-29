from __future__ import annotations

from copy import deepcopy

from app.schemas.catalogue_values import canonical_category, display_category

DEMO_CLOUD_HOST = "res.cloudinary.com/demo/"
FALLBACK_CATEGORY_MAP = {
    "dress": "dress",
    "dresses": "dress",
    "formal-dress": "dress",
    "ethnic-dress": "dress",
    "gown": "dress",
    "gowns": "dress",
    "saree": "saree",
    "sarees": "saree",
    "lehenga": "lehenga",
    "lehengas": "lehenga",
    "kurta": "kurta",
    "kurtas": "kurta",
    "kurta-set": "kurta",
    "kurta-sets": "kurta",
    "sherwani": "kurta",
    "sherwanis": "kurta",
    "indo-western-set": "kurta",
    "shirt": "shirt",
    "shirts": "shirt",
    "jacket": "shirt",
    "blazer": "shirt",
    "blazers": "shirt",
    "formal-shirt": "shirt",
    "t-shirt": "shirt",
    "trousers": "trousers",
    "jeans": "trousers",
    "skirt": "trousers",
    "footwear": "footwear",
    "mojari": "footwear",
    "mojaris": "footwear",
    "wedding-loafer": "footwear",
    "handbag": "handbag",
    "handbags": "handbag",
    "jewellery": "jewellery",
    "jewelry": "jewellery",
    "groom-brooch": "jewellery",
    "groom-necklace": "jewellery",
    "watch": "watch",
    "watches": "watch",
    "belt": "generic",
    "belts": "generic",
    "tie": "generic",
    "ties": "generic",
    "laptop-bag": "handbag",
    "laptop-bags": "handbag",
    "sunglasses": "sunglasses",
}


def is_demo_cloudinary_url(url: str | None) -> bool:
    return bool(url and DEMO_CLOUD_HOST in url)


def is_valid_image(image: dict | None) -> bool:
    if not image:
        return False
    url = image.get("cardUrl") or image.get("url")
    return bool(url and not is_demo_cloudinary_url(url))


def fallback_image_for_product(product: dict) -> dict:
    category_slug = canonical_category(product.get("category") or product.get("subcategory"))
    fallback_key = FALLBACK_CATEGORY_MAP.get(category_slug, "generic")
    display = display_category(category_slug or fallback_key)
    url = f"/images/products/fallback-{fallback_key}.svg"
    alt = f"Illustrated fallback image for {product.get('name') or display}"
    return {
        "url": url,
        "publicId": f"local-fallback/{fallback_key}",
        "alt": alt,
        "isPrimary": True,
        "width": 1000,
        "height": 1250,
        "format": "svg",
        "thumbnailUrl": url,
        "cardUrl": url,
        "detailUrl": url,
        "optimizedUrls": {
            "thumbnail": url,
            "card": url,
            "hero": url,
            "detail": url,
        },
    }


def normalize_image(image: dict) -> dict:
    normalized = deepcopy(image)
    optimized = normalized.get("optimizedUrls") or {}
    fallback_url = normalized.get("url") or ""
    thumbnail_url = normalized.get("thumbnailUrl") or optimized.get("thumbnail") or fallback_url
    card_url = normalized.get("cardUrl") or optimized.get("card") or fallback_url
    detail_url = (
        normalized.get("detailUrl")
        or optimized.get("detail")
        or optimized.get("hero")
        or fallback_url
    )
    normalized["thumbnailUrl"] = thumbnail_url
    normalized["cardUrl"] = card_url
    normalized["detailUrl"] = detail_url
    normalized["optimizedUrls"] = {
        "thumbnail": thumbnail_url,
        "card": card_url,
        "hero": optimized.get("hero") or detail_url,
        "detail": detail_url,
    }
    return normalized


def select_primary_product_image(product: dict) -> dict:
    images = [
        normalize_image(image) for image in product.get("images", []) if is_valid_image(image)
    ]
    primary = next((image for image in images if image.get("isPrimary")), None)
    if primary:
        return primary
    if images:
        return {**images[0], "isPrimary": True}
    return fallback_image_for_product(product)
