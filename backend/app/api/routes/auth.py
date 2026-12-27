from fastapi import APIRouter, Body, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user, get_db, rate_limit_auth
from app.core.rate_limit import get_client_ip
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    ForgotPasswordRequest,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    SupabaseSyncRequest,
    Token,
    UserResponse,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_auth)],
    summary="Register a new citizen account",
)
async def register(
    data: RegisterRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    service = AuthService(db)
    user, access_token, refresh_token = await service.register(
        data, ip_address=get_client_ip(request)
    )
    user_resp = await service.get_user_profile(user)
    return AuthResponse(user=user_resp, token=access_token, refresh_token=refresh_token)


@router.post(
    "/login",
    response_model=AuthResponse,
    dependencies=[Depends(rate_limit_auth)],
    summary="Authenticate user and receive JWT tokens",
)
async def login(
    data: LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    service = AuthService(db)
    user, access_token, refresh_token = await service.authenticate(
        data.email, data.password, ip_address=get_client_ip(request)
    )
    user_resp = await service.get_user_profile(user)
    return AuthResponse(user=user_resp, token=access_token, refresh_token=refresh_token)


@router.post(
    "/refresh",
    response_model=Token,
    dependencies=[Depends(rate_limit_auth)],
    summary="Rotate refresh token and issue fresh access token",
)
async def refresh(
    data: RefreshRequest,
    db: AsyncSession = Depends(get_db),
):
    service = AuthService(db)
    _, access_token, new_refresh = await service.refresh_tokens(data.refresh_token)
    return Token(access_token=access_token, refresh_token=new_refresh, token_type="bearer")


@router.post(
    "/supabase/sync",
    response_model=UserResponse,
    dependencies=[Depends(rate_limit_auth)],
    summary="Synchronize verified Supabase Auth session user into PostgreSQL",
)
async def sync_supabase_profile(
    request: Request,
    payload: SupabaseSyncRequest = Body(default_factory=SupabaseSyncRequest),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = AuthService(db)
    claims = getattr(request.state, "auth_claims", None)
    provider = getattr(request.state, "auth_provider", None)
    if provider == "supabase" and claims:
        user = await service.sync_supabase_user(
            claims, overrides=payload, ip_address=get_client_ip(request)
        )
        return await service.get_user_profile(user)
    return await service.get_user_profile(current_user)


@router.post(
    "/forgot-password",
    dependencies=[Depends(rate_limit_auth)],
    summary="Trigger password recovery email via configured Supabase Auth provider",
)
async def forgot_password(
    data: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db),
):
    service = AuthService(db)
    return await service.request_password_reset(data.email)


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
    summary="Logout user session and revoke tokens",
)
async def logout(
    request: Request,
    payload: LogoutRequest = Body(default_factory=LogoutRequest),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = AuthService(db)
    claims = getattr(request.state, "auth_claims", None)
    await service.logout(
        current_user=current_user,
        access_claims=claims,
        refresh_token=payload.refresh_token,
        revoke_all=payload.revoke_all,
    )
    return {"status": "success", "message": "Successfully logged out and session revoked."}
