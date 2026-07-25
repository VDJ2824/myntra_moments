from fastapi import APIRouter, Depends, Request, Response, status

from app.api.controllers import auth_controller
from app.api.dependencies.auth import get_auth_service, get_current_user
from app.core.limiter import limiter
from app.schemas.auth import LoginRequest, RegisterRequest
from app.schemas.common import ApiSuccessResponse
from app.schemas.user import UserEnvelope
from app.services.auth_service import AuthService

router = APIRouter(tags=["Authentication"])


@router.post(
    "/register",
    response_model=ApiSuccessResponse[UserEnvelope],
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit("5/minute")
async def register_user(
    request: Request,
    response: Response,
    payload: RegisterRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_controller.register(response, payload, auth_service)


@router.post("/login", response_model=ApiSuccessResponse[UserEnvelope])
@limiter.limit("5/minute")
async def login_user(
    request: Request,
    response: Response,
    payload: LoginRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_controller.login(response, payload, auth_service)


@router.post("/logout", response_model=ApiSuccessResponse[dict])
async def logout_user(response: Response):
    return await auth_controller.logout(response)


@router.get("/me", response_model=ApiSuccessResponse[UserEnvelope])
async def current_user(current_user: dict = Depends(get_current_user)):
    return await auth_controller.get_current_session(current_user)
