from fastapi import HTTPException, status

from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import UserModel
from app.repositories.user_repository import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest
from app.services.user_service import UserService


class AuthService:
    def __init__(self, user_repository: UserRepository, user_service: UserService):
        self.user_repository = user_repository
        self.user_service = user_service

    async def register_user(self, payload: RegisterRequest) -> tuple[dict, str]:
        existing_user = await self.user_repository.find_by_email(payload.email)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        user_document = UserModel.build(payload.model_dump(), hash_password(payload.password))
        created_user = await self.user_repository.create(user_document)
        token = create_access_token(str(created_user["_id"]))
        return self.user_service.serialize_user(created_user), token

    async def login_user(self, payload: LoginRequest) -> tuple[dict, str]:
        user = await self.user_repository.find_by_name(payload.name)
        if not user or not verify_password(payload.password, user["passwordHash"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid name or password."
            )

        token = create_access_token(str(user["_id"]))
        return self.user_service.serialize_user(user), token
