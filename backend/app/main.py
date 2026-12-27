import time
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from starlette.types import ASGIApp
from app.api.routes import (
    admin,
    auth,
    centers,
    chatbot,
    documents,
    services,
    users,
)
from app.core.config import settings
from app.core.logging import logger, setup_logging
from app.db.seed import seed_database
from app.db.session import AsyncSessionLocal, init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    logger.info(
        f"Starting {settings.PROJECT_NAME} v{settings.VERSION} [env={settings.ENVIRONMENT}]"
    )
    try:
        if settings.AUTO_INIT_DB:
            await init_db()
        if settings.SEED_ON_STARTUP:
            await seed_database()
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        logger.info("Database connectivity verified.")
    except Exception as exc:
        logger.error(f"Startup database check failed: {type(exc).__name__}")
        if settings.is_production:
            raise
    yield
    logger.info(f"Shutting down {settings.PROJECT_NAME}...")


ALLOWED_CORS_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
ALLOWED_CORS_HEADERS = [
    "Authorization",
    "Content-Type",
    "Accept",
    "X-Chat-Session",
    "X-Request-ID",
]


class CivicFastAPI(FastAPI):
    """FastAPI subclass whose outermost ASGI middleware is CORSMiddleware.

    Starlette puts ServerErrorMiddleware outside user_middleware by default, which drops CORS
    headers on unhandled HTTP 500 responses. Wrapping build_middleware_stack guarantees explicit
    origin CORS headers are present across 200, 4xx, and unhandled 500 responses alike.
    """

    def build_middleware_stack(self) -> ASGIApp:
        app_with_error_handler = super().build_middleware_stack()
        return CORSMiddleware(
            app_with_error_handler,
            allow_origins=settings.CORS_ORIGINS,
            allow_credentials=True,
            allow_methods=ALLOWED_CORS_METHODS,
            allow_headers=ALLOWED_CORS_HEADERS,
            expose_headers=["X-Request-ID"],
        )


def _get_or_create_request_id(request: Request) -> str:
    existing = getattr(request.state, "request_id", None)
    if isinstance(existing, str) and existing:
        return existing
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
    request.state.request_id = request_id
    return request_id


def _apply_security_headers(response: Response, request_id: str) -> Response:
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(self), camera=(), microphone=()"
    if settings.is_production:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


app = CivicFastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description=(
        "Production-hardened FastAPI backend for the Indian e-Governance Assistance System "
        "backed by Supabase PostgreSQL and Supabase Auth."
    ),
    lifespan=lifespan,
    docs_url="/docs" if not settings.is_production else None,
    redoc_url="/redoc" if not settings.is_production else None,
    openapi_url="/openapi.json" if not settings.is_production else None,
)


@app.middleware("http")
async def security_and_request_id_middleware(request: Request, call_next):
    request_id = _get_or_create_request_id(request)
    start = time.monotonic()

    response = await call_next(request)

    duration_ms = round((time.monotonic() - start) * 1000.0, 2)
    # Never log Authorization headers, request bodies, passwords, or tokens
    logger.info(
        f"[{request_id}] {request.method} {request.url.path} -> {response.status_code} ({duration_ms}ms)"
    )

    return _apply_security_headers(response, request_id)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    sanitized_errors = []
    for err in exc.errors():
        cleaned = {}
        for k, v in err.items():
            if k == "input":
                continue
            if k == "ctx" and isinstance(v, dict):
                cleaned[k] = {ck: str(cv) if isinstance(cv, Exception) else cv for ck, cv in v.items()}
            else:
                cleaned[k] = v
        sanitized_errors.append(cleaned)
    first_msg = (
        sanitized_errors[0].get("msg", "Invalid request payload.")
        if sanitized_errors
        else "Invalid request payload."
    )
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content=jsonable_encoder({
            "detail": first_msg,
            "errors": sanitized_errors,
            "path": str(request.url.path),
            "requestId": getattr(request.state, "request_id", None),
        }),
    )


@app.exception_handler(IntegrityError)
async def integrity_exception_handler(request: Request, exc: IntegrityError):
    request_id = _get_or_create_request_id(request)
    logger.warning(f"[{request_id}] Database integrity violation on {request.url.path}: {type(exc).__name__}")
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={
            "detail": "Resource conflict or relational constraint violation.",
            "path": str(request.url.path),
            "requestId": request_id,
        },
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    request_id = _get_or_create_request_id(request)
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.detail,
            "path": str(request.url.path),
            "requestId": request_id,
        },
        headers=exc.headers,
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    request_id = _get_or_create_request_id(request)
    logger.error(
        f"[{request_id}] Unhandled exception on {request.method} {request.url.path}: {type(exc).__name__}"
    )
    response = JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "An internal server error occurred.",
            "path": str(request.url.path),
            "requestId": request_id,
        },
    )
    return _apply_security_headers(response, request_id)


@app.get(
    "/api/health",
    tags=["System"],
    summary="Backend Liveness Check",
)
@app.get("/health", tags=["System"], include_in_schema=False)
async def health_check():
    return {
        "status": "healthy",
        "service": "e-governance-backend",
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
    }


@app.get(
    "/api/health/ready",
    tags=["System"],
    summary="Backend & Database Readiness Check",
)
async def readiness_check():
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        return {"status": "ready", "database": "connected"}
    except Exception as exc:
        logger.error(f"Readiness DB check failed: {type(exc).__name__}")
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "unavailable", "database": "disconnected"},
        )


@app.get("/", tags=["System"], include_in_schema=False)
async def root():
    return {
        "message": f"Welcome to the {settings.PROJECT_NAME} API.",
        "health": "/api/health",
    }


app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(services.router, prefix=settings.API_V1_STR)
app.include_router(documents.router, prefix=settings.API_V1_STR)
app.include_router(centers.router, prefix=settings.API_V1_STR)
app.include_router(chatbot.router, prefix=settings.API_V1_STR)
app.include_router(users.router, prefix=settings.API_V1_STR)
app.include_router(admin.router, prefix=settings.API_V1_STR)


if __name__ == "__main__":
    import os
    import uvicorn

    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=port,
        proxy_headers=settings.TRUST_PROXY_HEADERS,
        forwarded_allow_ips="*" if settings.TRUST_PROXY_HEADERS else None,
    )
