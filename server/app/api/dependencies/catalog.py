from fastapi import Depends

from app.api.dependencies.ai import get_ai_service
from app.api.dependencies.database import get_database
from app.repositories.delivery_rule_repository import DeliveryRuleRepository
from app.repositories.homepage_repository import HomepageRepository
from app.repositories.inventory_repository import InventoryRepository
from app.repositories.moment_repository import MomentRepository
from app.repositories.occasion_repository import OccasionRepository
from app.repositories.product_repository import ProductRepository
from app.repositories.review_repository import ReviewRepository
from app.repositories.review_summary_repository import ReviewSummaryRepository
from app.repositories.user_repository import UserRepository
from app.repositories.wishlist_repository import WishlistRepository
from app.services.admin_service import AdminService
from app.services.ai_service import AIService
from app.services.delivery_rule_service import DeliveryRuleService
from app.services.delivery_service import DeliveryService
from app.services.homepage_service import HomepageService
from app.services.image_service import ImageService
from app.services.inventory_service import InventoryService
from app.services.moment_service import MomentService
from app.services.occasion_service import OccasionService
from app.services.product_service import ProductService
from app.services.recommendation_assistant_service import RecommendationAssistantService
from app.services.recommendation_service import RecommendationService
from app.services.review_service import ReviewService
from app.services.review_summary_service import ReviewSummaryService
from app.services.taxonomy_service import TaxonomyService
from app.services.wishlist_service import WishlistService


def get_product_repository(database=Depends(get_database)) -> ProductRepository:
    return ProductRepository(database)


def get_inventory_repository(database=Depends(get_database)) -> InventoryRepository:
    return InventoryRepository(database)


def get_review_repository(database=Depends(get_database)) -> ReviewRepository:
    return ReviewRepository(database)


def get_delivery_rule_repository(database=Depends(get_database)) -> DeliveryRuleRepository:
    return DeliveryRuleRepository(database)


def get_occasion_repository(database=Depends(get_database)) -> OccasionRepository:
    return OccasionRepository(database)


def get_homepage_repository(database=Depends(get_database)) -> HomepageRepository:
    return HomepageRepository(database)


def get_moment_repository(database=Depends(get_database)) -> MomentRepository:
    return MomentRepository(database)


def get_review_summary_repository(database=Depends(get_database)) -> ReviewSummaryRepository:
    return ReviewSummaryRepository(database)


def get_wishlist_repository(database=Depends(get_database)) -> WishlistRepository:
    return WishlistRepository(database)


def get_user_repository(database=Depends(get_database)) -> UserRepository:
    return UserRepository(database)


def get_image_service() -> ImageService:
    return ImageService()


def get_inventory_service(
    inventory_repository: InventoryRepository = Depends(get_inventory_repository),
) -> InventoryService:
    return InventoryService(inventory_repository)


def get_product_service(
    product_repository: ProductRepository = Depends(get_product_repository),
    inventory_service: InventoryService = Depends(get_inventory_service),
) -> ProductService:
    return ProductService(product_repository, inventory_service)


def get_review_service(
    review_repository: ReviewRepository = Depends(get_review_repository),
    product_repository: ProductRepository = Depends(get_product_repository),
    review_summary_repository: ReviewSummaryRepository = Depends(get_review_summary_repository),
) -> ReviewService:
    return ReviewService(review_repository, product_repository, review_summary_repository)


def get_delivery_rule_service(
    delivery_rule_repository: DeliveryRuleRepository = Depends(get_delivery_rule_repository),
) -> DeliveryRuleService:
    return DeliveryRuleService(delivery_rule_repository)


def get_delivery_service(
    delivery_rule_repository: DeliveryRuleRepository = Depends(get_delivery_rule_repository),
) -> DeliveryService:
    return DeliveryService(delivery_rule_repository)


def get_occasion_service(
    occasion_repository: OccasionRepository = Depends(get_occasion_repository),
) -> OccasionService:
    return OccasionService(occasion_repository)


def get_homepage_service(
    homepage_repository: HomepageRepository = Depends(get_homepage_repository),
    occasion_service: OccasionService = Depends(get_occasion_service),
    product_service: ProductService = Depends(get_product_service),
    moment_repository: MomentRepository = Depends(get_moment_repository),
) -> HomepageService:
    return HomepageService(
        homepage_repository,
        occasion_service,
        product_service,
        moment_repository,
    )


def get_admin_service(
    product_repository: ProductRepository = Depends(get_product_repository),
    product_service: ProductService = Depends(get_product_service),
    inventory_repository: InventoryRepository = Depends(get_inventory_repository),
    delivery_rule_repository: DeliveryRuleRepository = Depends(get_delivery_rule_repository),
    occasion_repository: OccasionRepository = Depends(get_occasion_repository),
    homepage_service: HomepageService = Depends(get_homepage_service),
    image_service: ImageService = Depends(get_image_service),
) -> AdminService:
    return AdminService(
        product_repository,
        product_service,
        inventory_repository,
        delivery_rule_repository,
        occasion_repository,
        homepage_service,
        image_service,
    )


def get_recommendation_service(
    product_repository: ProductRepository = Depends(get_product_repository),
    occasion_repository: OccasionRepository = Depends(get_occasion_repository),
    user_repository: UserRepository = Depends(get_user_repository),
    product_service: ProductService = Depends(get_product_service),
    inventory_service: InventoryService = Depends(get_inventory_service),
    delivery_service: DeliveryService = Depends(get_delivery_service),
    ai_service: AIService = Depends(get_ai_service),
) -> RecommendationService:
    return RecommendationService(
        product_repository,
        occasion_repository,
        user_repository,
        product_service,
        inventory_service,
        delivery_service,
        ai_service,
    )


def get_review_summary_service(
    review_repository: ReviewRepository = Depends(get_review_repository),
    review_summary_repository: ReviewSummaryRepository = Depends(get_review_summary_repository),
    product_repository: ProductRepository = Depends(get_product_repository),
    ai_service: AIService = Depends(get_ai_service),
) -> ReviewSummaryService:
    return ReviewSummaryService(
        review_repository,
        review_summary_repository,
        product_repository,
        ai_service,
    )


def get_moment_service(
    moment_repository: MomentRepository = Depends(get_moment_repository),
    user_repository: UserRepository = Depends(get_user_repository),
    recommendation_service: RecommendationService = Depends(get_recommendation_service),
    ai_service: AIService = Depends(get_ai_service),
) -> MomentService:
    return MomentService(
        moment_repository,
        user_repository,
        recommendation_service,
        ai_service,
    )


def get_wishlist_service(
    wishlist_repository: WishlistRepository = Depends(get_wishlist_repository),
    product_repository: ProductRepository = Depends(get_product_repository),
) -> WishlistService:
    return WishlistService(wishlist_repository, product_repository)


def get_recommendation_assistant_service(
    ai_service: AIService = Depends(get_ai_service),
    recommendation_service: RecommendationService = Depends(get_recommendation_service),
) -> RecommendationAssistantService:
    return RecommendationAssistantService(ai_service, recommendation_service)


def get_taxonomy_service() -> TaxonomyService:
    return TaxonomyService()
