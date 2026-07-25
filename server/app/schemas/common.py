from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

ResponseDataT = TypeVar("ResponseDataT")


class ApiSuccessResponse(BaseModel, Generic[ResponseDataT]):
    success: bool = True
    message: str
    data: ResponseDataT


class ApiErrorResponse(BaseModel):
    success: bool = False
    message: str
    errors: dict[str, Any] | list[dict[str, Any]] = Field(default_factory=dict)
