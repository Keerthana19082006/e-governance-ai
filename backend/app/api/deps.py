from typing import Optional
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.core.rate_limit import get_client_ip, rate_limiter
from app.core.security import verify_bearer_token
from app.db.session import get_db
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/auth/login",
    auto_error=False,
)


async def get_current_user(
    request: Request,
    token: Optional[str] = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    verified = verify_bearer_token(token)
    if not verified:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    provider, claims = verified
    request.state.auth_provider = provider
    request.state.auth_claims = claims

    user_repo = UserRepository(db)

    if provider == "local":
        jti = claims.get("jti")
        if jti and await user_repo.is_access_token_revoked(jti):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session has been logged out or revoked.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        user_id = claims.get("sub")
        user = await user_repo.get_by_id(user_id) if user_id else None
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User associated with token no longer exists.",
                headers={"WWW-Authenticate": "Bearer"},
            )
    else:
        token_sid = claims.get("jti") or claims.get("session_id")
        if token_sid and await user_repo.is_access_token_revoked(str(token_sid)):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session has been logged out or revoked.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        supabase_uid = claims.get("sub")
        user = await user_repo.get_by_supabase_uid(supabase_uid) if supabase_uid else None
        if not user:
            auth_service = AuthService(db)
            user = await auth_service.sync_supabase_user(
                claims,
                ip_address=get_client_ip(request),
                record_login_audit=False,
            )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive.",
        )

    return user


async def get_optional_current_user(
    request: Request,
    token: Optional[str] = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> Optional[User]:
    if not token:
        return None
    return await get_current_user(request=request, token=token, db=db)


async def get_current_admin_user(
    current_user: User = Depends(get_current_user),
) -> User:
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: Administrative privileges required.",
        )
    return current_user


async def rate_limit_chatbot(request: Request) -> None:
    ip = get_client_ip(request)
    rate_limiter.check(f"chatbot:{ip}", limit=settings.CHATBOT_RATE_LIMIT_PER_MINUTE)


async def rate_limit_auth(request: Request) -> None:
    ip = get_client_ip(request)
    rate_limiter.check(f"auth:{ip}", limit=settings.AUTH_RATE_LIMIT_PER_MINUTE)
