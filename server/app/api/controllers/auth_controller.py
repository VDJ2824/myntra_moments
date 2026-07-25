from fastapi import Response

from app.core.config import get_settings
from app.schemas.auth import LoginRequest, RegisterRequest
from app.services.auth_service import AuthService
from app.utils.responses import success_response

settings = get_settings()


def _apply_auth_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=settings.cookie_name,
        value=token,
        httponly=True,
        secure=settings.resolved_cookie_secure,
        samesite=settings.resolved_cookie_samesite,
        domain=settings.cookie_domain,
        max_age=settings.jwt_expires_in_minutes * 60,
        path="/",
    )


async def register(response: Response, payload: RegisterRequest, auth_service: AuthService):
    user, token = await auth_service.register_user(payload)
    _apply_auth_cookie(response, token)
    return success_response(message="Registration completed successfully.", data={"user": user})


async def login(response: Response, payload: LoginRequest, auth_service: AuthService):
    user, token = await auth_service.login_user(payload)
    _apply_auth_cookie(response, token)
    return success_response(message="Login successful.", data={"user": user})


async def logout(response: Response):
    response.delete_cookie(
        key=settings.cookie_name,
        path="/",
        domain=settings.cookie_domain,
        secure=settings.resolved_cookie_secure,
        samesite=settings.resolved_cookie_samesite,
    )
    return success_response(message="Logout successful.")


async def get_current_session(current_user: dict):
    return success_response(message="Session restored.", data={"user": current_user})
