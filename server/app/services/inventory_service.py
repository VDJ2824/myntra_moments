from app.schemas.inventory import InventoryRecordPublic


class InventoryService:
    def __init__(self, inventory_repository):
        self.inventory_repository = inventory_repository

    async def get_inventory_for_sku(self, sku: str) -> list[dict]:
        inventory = await self.inventory_repository.get_by_sku(sku)
        return [InventoryRecordPublic(**record).model_dump(mode="json") for record in inventory]

    async def map_inventory_by_sku(self, skus: list[str]) -> dict[str, list[dict]]:
        records = await self.inventory_repository.list_by_skus(skus)
        grouped: dict[str, list[dict]] = {sku: [] for sku in skus}
        for record in records:
            grouped.setdefault(record["sku"], []).append(
                InventoryRecordPublic(**record).model_dump(mode="json")
            )
        return grouped
