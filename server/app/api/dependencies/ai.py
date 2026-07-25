from fastapi import Depends

from app.ai.provider import AIProviderRouter
from app.services.ai_service import AIService


def get_ai_provider_router() -> AIProviderRouter:
    return AIProviderRouter()


def get_ai_service(
    provider_router: AIProviderRouter = Depends(get_ai_provider_router),
) -> AIService:
    return AIService(provider_router)
