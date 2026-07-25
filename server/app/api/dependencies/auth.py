import jwt
from fastapi import Cookie, Depends, HTTPException, Request, status

from app.api.dependencies.database import get_database
from app.core.config import get_settings
from app.core.security import decode_access_token
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService
from app.services.user_service import UserService

settings = get_settings()


def get_user_repository(database=Depends(get_database)) -> UserRepository:
    return UserRepository(database)


def get_user_service() -> UserService:
    return UserService()


def get_auth_service(
    user_repository: UserRepository = Depends(get_user_repository),
    user_service: UserService = Depends(get_user_service),
) -> AuthService:
    return AuthService(user_repository, user_service)


async def get_current_user(
    request: Request,
    token: str | None = Cookie(default=None, alias=settings.cookie_name),
    user_repository: UserRepository = Depends(get_user_repository),
    user_service: UserService = Depends(get_user_service),
):
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    try:
        payload = decode_access_token(token)
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session.",
        ) from exc

    user = await user_repository.find_by_id(payload["sub"])
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User session is no longer valid.",
        )

    request.state.current_user_id = payload["sub"]
    return user_service.serialize_user(user)


async def require_admin(current_user: dict = Depends(get_current_user)) -> dict:
    if current_user.get("role") != "ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required.")
    return current_user
