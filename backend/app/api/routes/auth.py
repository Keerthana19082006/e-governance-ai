from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    Token,
    UserResponse,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new citizen account",
)
async def register(
    data: RegisterRequest,
    db: AsyncSession = Depends(get_db),
):
    service = AuthService(db)
    user, access_token, refresh_token = await service.register(data)
    user_resp = await service.get_user_profile(user)
    return AuthResponse(user=user_resp, token=access_token, refresh_token=refresh_token)


@router.post(
    "/login",
    response_model=AuthResponse,
    summary="Authenticate user and receive JWT tokens",
)
async def login(
    data: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    service = AuthService(db)
    user, access_token, refresh_token = await service.authenticate(data.email, data.password)
    user_resp = await service.get_user_profile(user)
    return AuthResponse(user=user_resp, token=access_token, refresh_token=refresh_token)


@router.post(
    "/refresh",
    response_model=Token,
    summary="Refresh access token using refresh token",
)
async def refresh(
    data: RefreshRequest,
    db: AsyncSession = Depends(get_db),
):
    service = AuthService(db)
    _, access_token, new_refresh = await service.refresh_tokens(data.refresh_token)
    return Token(access_token=access_token, refresh_token=new_refresh, token_type="bearer")


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current authenticated user profile",
)
async def get_me(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = AuthService(db)
    return await service.get_user_profile(current_user)


@router.post(
    "/logout",
    summary="Logout user session",
)
async def logout(
    current_user: User = Depends(get_current_user),
):
    return {"status": "success", "message": "Successfully logged out."}
