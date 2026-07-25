from __future__ import annotations

from app.utils.product_images import (
    fallback_image_for_product,
    select_primary_product_image,
)


def test_select_primary_product_image_rejects_cloudinary_demo_urls():
    product = {
        "name": "Blush Midi Dress",
        "category": "Dresses",
        "images": [
            {
                "url": "https://res.cloudinary.com/demo/image/upload/v1/myntra-moments/products/fake-primary.jpg",
                "publicId": "myntra-moments/products/fake-primary",
                "alt": "Broken demo image",
                "isPrimary": True,
            }
        ],
    }

    image = select_primary_product_image(product)

    assert image["url"] == "/images/products/fallback-dress.svg"
    assert image["publicId"] == "local-fallback/dress"
    assert image["isPrimary"] is True


def test_select_primary_product_image_uses_first_valid_when_no_primary():
    product = {
        "name": "Navy Shirt",
        "category": "Shirts",
        "images": [
            {
                "url": "/images/products/fallback-shirt.svg",
                "publicId": "local-fallback/shirt",
                "alt": "Fallback shirt",
                "isPrimary": False,
            }
        ],
    }

    image = select_primary_product_image(product)

    assert image["url"] == "/images/products/fallback-shirt.svg"
    assert image["isPrimary"] is True
    assert image["cardUrl"] == "/images/products/fallback-shirt.svg"


def test_fallback_image_contains_complete_metadata():
    image = fallback_image_for_product({"name": "Classic Watch", "category": "Watches"})

    assert image["url"] == "/images/products/fallback-watch.svg"
    assert image["width"] == 1000
    assert image["height"] == 1250
    assert image["format"] == "svg"
    assert image["optimizedUrls"]["thumbnail"] == image["thumbnailUrl"]
    assert image["optimizedUrls"]["card"] == image["cardUrl"]
    assert image["optimizedUrls"]["detail"] == image["detailUrl"]


def test_select_primary_product_image_repairs_null_optimized_urls():
    product = {
        "name": "Wedding Saree",
        "category": "Sarees",
        "images": [
            {
                "url": "https://res.cloudinary.com/example/image/upload/wedding-saree.jpg",
                "publicId": "wedding-saree",
                "alt": "Wedding saree",
                "isPrimary": True,
                "optimizedUrls": {"thumbnail": None, "card": None, "hero": None},
                "thumbnailUrl": None,
                "cardUrl": None,
                "detailUrl": None,
            }
        ],
    }

    image = select_primary_product_image(product)

    assert image["thumbnailUrl"] == product["images"][0]["url"]
    assert image["cardUrl"] == product["images"][0]["url"]
    assert image["detailUrl"] == product["images"][0]["url"]
    assert image["optimizedUrls"]["thumbnail"] == product["images"][0]["url"]
    assert image["optimizedUrls"]["card"] == product["images"][0]["url"]
    assert image["optimizedUrls"]["hero"] == product["images"][0]["url"]
