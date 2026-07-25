from app.schemas.homepage import HomepageCarouselSlide


class HomepageService:
    def __init__(
        self,
        homepage_repository,
        occasion_service,
        product_service,
        moment_repository=None,
    ):
        self.homepage_repository = homepage_repository
        self.occasion_service = occasion_service
        self.product_service = product_service
        self.moment_repository = moment_repository

    async def get_homepage_data(self, current_user: dict | None = None) -> dict:
        slides = await self.homepage_repository.list_active_slides()
        occasions = await self.occasion_service.list_occasions()
        featured = await self.product_service.list_featured_products(limit=8)
        featured_saved_moment = None
        if current_user and self.moment_repository is not None:
            featured_saved_moment = await self.moment_repository.latest_for_user(current_user["id"])
            if featured_saved_moment:
                delivery_snapshot = featured_saved_moment["selectedCombination"][
                    "deliveryEstimateSnapshot"
                ]
                featured_saved_moment = {
                    "id": featured_saved_moment.get("_id") or featured_saved_moment.get("id"),
                    "name": featured_saved_moment["name"],
                    "occasion": featured_saved_moment["occasion"],
                    "budget": featured_saved_moment["budget"],
                    "requiredDate": featured_saved_moment["requiredDate"],
                    "deliveryStatus": delivery_snapshot["deliveryStatus"],
                }
        if featured_saved_moment is None and current_user:
            legacy_saved_moments = current_user.get("savedMoments", [])
            if legacy_saved_moments:
                featured_saved_moment = legacy_saved_moments[0]
        return {
            "carousel": [
                HomepageCarouselSlide(**self._normalize_slide(slide)).model_dump(mode="json")
                for slide in slides
            ],
            "occasions": occasions,
            "featuredProducts": featured,
            "featuredSavedMoment": featured_saved_moment,
        }

    @staticmethod
    def _normalize_slide(slide: dict) -> dict:
        payload = {**slide, "id": slide.get("id") or slide.get("_id")}
        payload.pop("_id", None)
        return payload

    async def list_carousel_slides(self) -> list[dict]:
        slides = await self.homepage_repository.list_all_slides()
        return [
            HomepageCarouselSlide(**self._normalize_slide(slide)).model_dump(mode="json")
            for slide in slides
        ]

    async def upsert_slide(self, payload: dict) -> dict:
        slide = await self.homepage_repository.upsert_slide(payload)
        return HomepageCarouselSlide(**self._normalize_slide(slide)).model_dump(mode="json")
