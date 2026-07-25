from fastapi import Depends

from app.api.dependencies.auth import get_user_repository, get_user_service
from app.repositories.user_repository import UserRepository
from app.services.profile_service import ProfileService
from app.services.user_service import UserService


def get_profile_service(
    user_repository: UserRepository = Depends(get_user_repository),
    user_service: UserService = Depends(get_user_service),
) -> ProfileService:
    return ProfileService(user_repository, user_service)
