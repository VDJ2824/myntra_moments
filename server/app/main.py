from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.api.routes import (
    admin,
    ai,
    auth,
    health,
    homepage,
    moments,
    occasions,
    products,
    profile,
    recommendations,
    wishlist,
)
from app.core.config import get_settings
from app.core.errors import (
    http_exception_handler,
    unhandled_exception_handler,
    validation_exception_handler,
)
from app.core.limiter import limiter
from app.core.logging import configure_logging
from app.core.middleware import RequestLoggingMiddleware, SecurityHeadersMiddleware
from app.db.indexes import ensure_indexes
from app.db.mongo import close_mongo_connection, connect_to_mongo
from app.schemas.common import ApiSuccessResponse
from app.utils.responses import success_response

settings = get_settings()
configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_to_mongo(app)
    if app.state.mongo_db is not None:
        await ensure_indexes(app.state.mongo_db)
    yield
    await close_mongo_connection(app)


app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
    version="0.4.0",
    lifespan=lifespan,
)
app.state.limiter = limiter
app.state.mongo_client = None
app.state.mongo_db = None
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(SlowAPIMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix=settings.api_prefix)
app.include_router(auth.router, prefix=f"{settings.api_prefix}/auth")
app.include_router(profile.router, prefix=f"{settings.api_prefix}/profile")
app.include_router(products.router, prefix=settings.api_prefix)
app.include_router(occasions.router, prefix=settings.api_prefix)
app.include_router(homepage.router, prefix=settings.api_prefix)
app.include_router(admin.router, prefix=settings.api_prefix)
app.include_router(ai.router, prefix=settings.api_prefix)
app.include_router(recommendations.router, prefix=settings.api_prefix)
app.include_router(recommendations.legacy_router, prefix=settings.api_prefix)
app.include_router(moments.router, prefix=settings.api_prefix)
app.include_router(wishlist.router, prefix=settings.api_prefix)


@app.get("/", response_model=ApiSuccessResponse[dict])
async def root():
    return success_response(message="Myntra Moments API is running.")
