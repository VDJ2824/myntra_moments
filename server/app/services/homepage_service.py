import logging

from pydantic import ValidationError

from app.schemas.homepage import HomepageCarouselSlide

logger = logging.getLogger(__name__)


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
            "carousel": self._serialize_slides(slides),
            "occasions": occasions,
            "featuredProducts": featured,
            "featuredSavedMoment": featured_saved_moment,
        }

    @staticmethod
    def _normalize_slide(slide: dict) -> dict:
        payload = {**slide, "id": slide.get("id") or slide.get("_id")}
        payload.pop("_id", None)
        HomepageService._normalize_cta_fields(payload)
        HomepageService._normalize_image_fields(payload)
        return payload

    @staticmethod
    def _normalize_cta_fields(payload: dict) -> None:
        cta_label = payload.get("ctaLabel")
        cta_href = payload.get("ctaHref")
        if cta_label and cta_href:
            return

        candidate_actions: list[dict] = []
        for key in ("secondaryAction", "secondaryCta", "cta"):
            value = payload.get(key)
            if isinstance(value, dict):
                candidate_actions.append(value)

        actions = payload.get("actions")
        if isinstance(actions, list):
            candidate_actions.extend(action for action in actions if isinstance(action, dict))

        primary_action = payload.get("primaryAction")
        if isinstance(primary_action, dict):
            candidate_actions.append(primary_action)

        normalized_actions = []
        for action in candidate_actions:
            label = action.get("label") or action.get("text")
            href = action.get("href") or action.get("to")
            if not label or not href:
                continue
            normalized_actions.append({"label": label, "href": href})

        for action in normalized_actions:
            if action["href"] != "/moments/builder" and action["label"] != "Start a Moment":
                payload["ctaLabel"] = action["label"]
                payload["ctaHref"] = action["href"]
                return

        for action in normalized_actions:
            payload["ctaLabel"] = action["label"]
            payload["ctaHref"] = action["href"]
            return

        payload.setdefault("ctaLabel", "Browse Moments")
        payload.setdefault("ctaHref", "/moments")

    @staticmethod
    def _normalize_image_fields(payload: dict) -> None:
        image = payload.get("image")
        if not isinstance(image, dict):
            return

        base_url = image.get("url") or image.get("thumbnailUrl") or image.get("cardUrl")
        optimized = image.get("optimizedUrls")
        if not isinstance(optimized, dict):
            optimized = {}

        hero_url = optimized.get("hero") or image.get("url") or image.get("cardUrl")
        thumbnail_url = (
            optimized.get("thumbnail") or image.get("thumbnailUrl") or base_url or hero_url
        )
        card_url = optimized.get("card") or image.get("cardUrl") or base_url or hero_url
        detail_url = optimized.get("detail") or image.get("detailUrl") or base_url or hero_url

        image["optimizedUrls"] = {
            "thumbnail": thumbnail_url,
            "card": card_url,
            "hero": hero_url or thumbnail_url or card_url,
            "detail": detail_url,
        }
        image.setdefault("thumbnailUrl", thumbnail_url)
        image.setdefault("cardUrl", card_url)
        image.setdefault("detailUrl", detail_url)

    def _serialize_slides(self, slides: list[dict]) -> list[dict]:
        serialized: list[dict] = []
        for slide in slides:
            try:
                serialized.append(
                    HomepageCarouselSlide(**self._normalize_slide(slide)).model_dump(mode="json")
                )
            except ValidationError:
                slide_id = slide.get("id") or slide.get("_id") or "<unknown>"
                logger.warning("Skipping malformed homepage slide '%s'", slide_id, exc_info=True)
        return serialized

    async def list_carousel_slides(self) -> list[dict]:
        slides = await self.homepage_repository.list_all_slides()
        return self._serialize_slides(slides)

    async def upsert_slide(self, payload: dict) -> dict:
        slide = await self.homepage_repository.upsert_slide(payload)
        return HomepageCarouselSlide(**self._normalize_slide(slide)).model_dump(mode="json")
