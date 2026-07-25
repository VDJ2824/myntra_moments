import logging

from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

logger = logging.getLogger("myntra_moments.api")


def http_exception_handler(_, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code, content={"success": False, "message": exc.detail, "errors": {}}
    )


async def validation_exception_handler(_, exc: RequestValidationError):
    sanitized_errors = []
    for error in exc.errors():
        error_copy = dict(error)
        if "ctx" in error_copy:
            error_copy["ctx"] = {key: str(value) for key, value in error_copy["ctx"].items()}
        sanitized_errors.append(error_copy)
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "message": "Request validation failed.",
            "errors": sanitized_errors,
        },
    )


async def unhandled_exception_handler(_, exc: Exception):
    logger.exception("Unhandled application error", exc_info=exc)
    return JSONResponse(
        status_code=500,
        content={"success": False, "message": "Internal server error.", "errors": {}},
    )
