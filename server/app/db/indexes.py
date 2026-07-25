from pymongo import ASCENDING, DESCENDING


async def ensure_indexes(database) -> None:
    await database.users.create_index("email", unique=True)
    existing_product_indexes = await database.products.index_information()
    if "occasions_1_styles_1" in existing_product_indexes:
        await database.products.drop_index("occasions_1_styles_1")
    await database.products.create_index("slug", unique=True)
    await database.products.create_index([("category", ASCENDING), ("subcategory", ASCENDING)])
    await database.products.create_index("occasions")
    await database.products.create_index("styles")
    await database.products.create_index("occasionSlugs")
    await database.products.create_index([("brand", ASCENDING), ("discountedPrice", ASCENDING)])
    await database.products.create_index([("averageRating", DESCENDING), ("createdAt", DESCENDING)])
    await database.inventory.create_index("sku")
    await database.reviews.create_index([("productId", ASCENDING), ("createdAt", DESCENDING)])
    await database.reviews.create_index([("userId", ASCENDING), ("updatedAt", DESCENDING)])
    await database.moments.create_index([("userId", ASCENDING), ("createdAt", DESCENDING)])
    await database.wishlist.create_index(
        [("userId", ASCENDING), ("productId", ASCENDING)], unique=True
    )
    await database.review_summaries.create_index("updatedAt")
    await database.delivery_rules.create_index(
        [("sourceCity", ASCENDING), ("destinationCity", ASCENDING)]
    )
    await database.occasions.create_index("slug", unique=True)
