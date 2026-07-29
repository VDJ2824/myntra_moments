import pytest

from app.scripts.seed import load_seed_payloads, validate_seed_payloads


@pytest.mark.asyncio
async def test_inventory_lookup(catalog_services):
    sku = catalog_services["product_repo"].products["prod-001"]["variants"][0]["sku"]
    inventory = await catalog_services["inventory_service"].get_inventory_for_sku(sku)
    assert inventory
    assert all(record["sku"] == sku for record in inventory)


@pytest.mark.asyncio
async def test_delivery_rule_lookup(catalog_services):
    rule = await catalog_services["delivery_rule_service"].get_delivery_rule("Delhi", "Mumbai")
    assert rule["sourceCity"] == "Delhi"
    assert rule["destinationCity"] == "Mumbai"


def test_seed_data_relationships():
    validated = validate_seed_payloads(load_seed_payloads())
    assert len(validated["products"]) == 368
    assert len(validated["reviews"]) == 424
    assert len(validated["occasions"]) == 6
    assert len(validated["delivery_rules"]) == 36


def test_duplicate_sku_detection():
    payloads = load_seed_payloads()
    duplicated = payloads["products"][0].copy()
    duplicated["id"] = "prod-999"
    duplicated["slug"] = "duplicate-slug-test"
    payloads["products"].append(duplicated)

    with pytest.raises(ValueError, match="Duplicate SKU detected"):
        validate_seed_payloads(payloads)
