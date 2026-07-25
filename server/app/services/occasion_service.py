from app.schemas.occasion import OccasionPublic


class OccasionService:
    def __init__(self, occasion_repository):
        self.occasion_repository = occasion_repository

    async def list_occasions(self) -> list[dict]:
        occasions = await self.occasion_repository.list_active()
        return [OccasionPublic(**occasion).model_dump(mode="json") for occasion in occasions]
