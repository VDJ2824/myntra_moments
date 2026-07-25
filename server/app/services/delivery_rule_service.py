from fastapi import HTTPException, status

from app.schemas.delivery_rule import DeliveryRulePublic


class DeliveryRuleService:
    def __init__(self, delivery_rule_repository):
        self.delivery_rule_repository = delivery_rule_repository

    async def get_delivery_rule(self, source_city: str, destination_city: str) -> dict:
        rule = await self.delivery_rule_repository.get_rule(source_city, destination_city)
        if not rule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Delivery rule not found."
            )
        return DeliveryRulePublic(**rule).model_dump(mode="json")
