from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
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
from app.db.session import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    logger.info(f"Starting {settings.PROJECT_NAME} v{settings.VERSION}...")
    try:
        await init_db()
        await seed_database()
        logger.info("Application bootstrap & verified database seeding complete.")
    except Exception as e:
        logger.error(f"Failed to bootstrap database on startup: {e}")
    yield
    logger.info(f"Shutting down {settings.PROJECT_NAME}...")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="""
# 🇮🇳 e-Governance Assistance System — Backend API

An enterprise-grade, secure, and scalable FastAPI backend providing:
* **Government Service Guidance & Search** (PAN, Aadhaar, Passport, Voter ID, Certificates, Welfare)
* **Official Document Requirements & Verification Rules**
* **Application Step-by-Step Guidance & Official Portals**
* **Geospatial Nearby Service Center Search (CSC, ASK, PSK, e-Sevai)**
* **Grounded AI Multilingual Chatbot (English, Tamil, Telugu, Hindi)**
* **Role-Based Authentication (Citizen & Admin RBAC) via JWT & Bcrypt**
* **Portal Analytics & Comprehensive Administrative Audit Logging**
    """,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS if isinstance(settings.CORS_ORIGINS, list) else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global Exception Handler
@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception on {request.method} {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "An internal server error occurred. Our engineering team has been notified.",
            "path": str(request.url.path),
        },
    )


# Health Endpoints
@app.get(
    "/api/health",
    tags=["System"],
    summary="Backend Health Check",
    response_description="System operational status",
)
@app.get(
    "/health",
    tags=["System"],
    include_in_schema=False,
)
async def health_check():
    return {
        "status": "healthy",
        "service": "e-governance-backend",
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
    }


@app.get(
    "/",
    tags=["System"],
    include_in_schema=False,
)
async def root():
    return {
        "message": f"Welcome to the {settings.PROJECT_NAME} API.",
        "documentation": "/docs",
        "health": "/api/health",
    }


# Include Routers under /api
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(services.router, prefix=settings.API_V1_STR)
app.include_router(documents.router, prefix=settings.API_V1_STR)
app.include_router(centers.router, prefix=settings.API_V1_STR)
app.include_router(chatbot.router, prefix=settings.API_V1_STR)
app.include_router(users.router, prefix=settings.API_V1_STR)
app.include_router(admin.router, prefix=settings.API_V1_STR)
