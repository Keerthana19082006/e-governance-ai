from datetime import datetime, timezone
from typing import Any, Dict, Optional, Tuple
import httpx
from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.core.logging import logger
from app.core.security import (
    create_token_pair,
    decode_local_token,
    get_password_hash,
    verify_password,
)
from app.models.user import User
from app.repositories.audit_repository import AuditRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import RegisterRequest, SupabaseSyncRequest, UserResponse


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)
        self.audit_repo = AuditRepository(db)

    async def register(
        self, data: RegisterRequest, ip_address: Optional[str] = None
    ) -> Tuple[User, str, str]:
        existing = await self.user_repo.get_by_email(data.email)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A user with this email address already exists.",
            )

        hashed_password = get_password_hash(data.password)
        # Least-privilege guarantee: public registration ALWAYS assigns 'citizen'
        user = await self.user_repo.create_user(
            name=data.name,
            email=data.email,
            hashed_password=hashed_password,
            role="citizen",
            phone=data.phone,
            state=data.state,
            auth_provider="email",
        )

        pair = create_token_pair(subject=user.id, role=user.role)
        await self.user_repo.create_refresh_token(
            user_id=user.id,
            jti=pair.refresh_jti,
            token_family=pair.token_family,
            expires_at=pair.refresh_expires_at,
        )
        await self.user_repo.update_user(user, {"last_login_at": datetime.now(timezone.utc)})
        await self.db.commit()
        return user, pair.access_token, pair.refresh_token

    async def authenticate(
        self, email: str, password: str, ip_address: Optional[str] = None
    ) -> Tuple[User, str, str]:
        user = await self.user_repo.get_by_email(email)
        if not user or not verify_password(password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive. Please contact support.",
            )

        pair = create_token_pair(subject=user.id, role=user.role)
        await self.user_repo.create_refresh_token(
            user_id=user.id,
            jti=pair.refresh_jti,
            token_family=pair.token_family,
            expires_at=pair.refresh_expires_at,
        )
        await self.user_repo.update_user(user, {"last_login_at": datetime.now(timezone.utc)})

        if user.role == "admin":
            await self.audit_repo.log_action(
                admin_id=user.id,
                admin_email=user.email,
                action="LOGIN",
                entity_type="USER",
                entity_id=user.id,
                details={"provider": "email"},
                ip_address=ip_address,
            )

        await self.db.commit()
        return user, pair.access_token, pair.refresh_token

    async def refresh_tokens(self, refresh_token: str) -> Tuple[User, str, str]:
        payload = decode_local_token(refresh_token, expected_type="refresh")
        if not payload:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token.",
            )

        user_id = payload.get("sub")
        jti = payload.get("jti")
        if not user_id or not jti:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token payload.",
            )

        rt = await self.user_repo.get_refresh_token_by_jti(jti)
        if not rt:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh session not recognized.",
            )

        # Reuse detection: if an already rotated/revoked token is replayed, revoke the family
        if rt.revoked_at is not None:
            await self.user_repo.revoke_token_family(rt.token_family)
            await self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token reuse detected. Session has been revoked.",
            )

        expires_at = rt.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at < datetime.now(timezone.utc):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token has expired.",
            )

        user = await self.user_repo.get_by_id(user_id)
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive.",
            )

        await self.user_repo.revoke_refresh_token(rt)
        new_pair = create_token_pair(
            subject=user.id,
            role=user.role,
            token_family=rt.token_family,
        )
        await self.user_repo.create_refresh_token(
            user_id=user.id,
            jti=new_pair.refresh_jti,
            token_family=new_pair.token_family,
            expires_at=new_pair.refresh_expires_at,
        )
        await self.db.commit()
        return user, new_pair.access_token, new_pair.refresh_token

    async def logout(
        self,
        current_user: User,
        access_claims: Optional[Dict[str, Any]] = None,
        refresh_token: Optional[str] = None,
        revoke_all: bool = False,
    ) -> None:
        if access_claims and access_claims.get("exp"):
            token_id = access_claims.get("jti") or access_claims.get("session_id")
            if token_id:
                exp_dt = datetime.fromtimestamp(int(access_claims["exp"]), tz=timezone.utc)
                await self.user_repo.revoke_access_token_jti(
                    jti=str(token_id),
                    user_id=current_user.id,
                    expires_at=exp_dt,
                )

        if revoke_all:
            await self.user_repo.revoke_all_user_refresh_tokens(current_user.id)
        elif refresh_token:
            rt_payload = decode_local_token(refresh_token, expected_type="refresh")
            if rt_payload and rt_payload.get("sub") == current_user.id and rt_payload.get("jti"):
                rt = await self.user_repo.get_refresh_token_by_jti(rt_payload["jti"])
                if rt and rt.revoked_at is None:
                    await self.user_repo.revoke_refresh_token(rt)

        await self.db.commit()

    async def sync_supabase_user(
        self,
        claims: Dict[str, Any],
        overrides: Optional[SupabaseSyncRequest] = None,
        ip_address: Optional[str] = None,
        record_login_audit: bool = True,
    ) -> User:
        supabase_uid = claims.get("sub")
        email = (claims.get("email") or "").lower().strip()
        if not supabase_uid or not email:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Supabase token missing required subject or verified email claim.",
            )

        app_meta = claims.get("app_metadata") or {}
        user_meta = claims.get("user_metadata") or {}
        provider = str(app_meta.get("provider") or "email").lower()
        email_verified = bool(
            claims.get("email_verified")
            or user_meta.get("email_verified")
            or app_meta.get("provider") == "google"
        )
        display_name = (
            (overrides.name if overrides and overrides.name else None)
            or user_meta.get("full_name")
            or user_meta.get("name")
            or email.split("@")[0]
        )
        avatar_url = user_meta.get("avatar_url") or user_meta.get("picture")

        user = await self.user_repo.get_by_supabase_uid(supabase_uid)
        if not user:
            existing_by_email = await self.user_repo.get_by_email(email)
            if existing_by_email:
                if not email_verified:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Email verification required before linking existing account.",
                    )
                if existing_by_email.supabase_uid and existing_by_email.supabase_uid != supabase_uid:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="Account email is already linked to a different identity.",
                    )
                update_fields: Dict[str, Any] = {
                    "supabase_uid": supabase_uid,
                    "auth_provider": provider,
                    "last_login_at": datetime.now(timezone.utc),
                }
                if avatar_url and not existing_by_email.avatar_url:
                    update_fields["avatar_url"] = avatar_url
                if overrides:
                    if overrides.phone is not None:
                        update_fields["phone"] = overrides.phone.strip() or None
                    if overrides.state is not None:
                        update_fields["state"] = overrides.state.strip() or None
                user = await self.user_repo.update_user(existing_by_email, update_fields)
            else:
                try:
                    # Authoritative role is ALWAYS 'citizen' on initial sync; admins are promoted server-side only
                    user = await self.user_repo.create_user(
                        name=display_name,
                        email=email,
                        hashed_password=None,
                        role="citizen",
                        phone=overrides.phone if overrides else None,
                        state=overrides.state if overrides else None,
                        supabase_uid=supabase_uid,
                        auth_provider=provider,
                        avatar_url=avatar_url,
                    )
                    await self.user_repo.update_user(
                        user, {"last_login_at": datetime.now(timezone.utc)}
                    )
                except IntegrityError:
                    await self.db.rollback()
                    user = (
                        await self.user_repo.get_by_supabase_uid(supabase_uid)
                        or await self.user_repo.get_by_email(email)
                    )
                    if not user:
                        raise
        else:
            update_fields = {"last_login_at": datetime.now(timezone.utc)}
            if avatar_url and user.avatar_url != avatar_url:
                update_fields["avatar_url"] = avatar_url
            if overrides:
                if overrides.name:
                    update_fields["name"] = overrides.name.strip()
                if overrides.phone is not None:
                    update_fields["phone"] = overrides.phone.strip() or None
                if overrides.state is not None:
                    update_fields["state"] = overrides.state.strip() or None
            user = await self.user_repo.update_user(user, update_fields)

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive.",
            )

        if record_login_audit and user.role == "admin":
            await self.audit_repo.log_action(
                admin_id=user.id,
                admin_email=user.email,
                action="LOGIN",
                entity_type="USER",
                entity_id=user.id,
                details={"provider": f"supabase:{provider}"},
                ip_address=ip_address,
            )

        await self.db.commit()
        return user

    async def request_password_reset(self, email: str) -> Dict[str, str]:
        if not settings.SUPABASE_URL or not settings.SUPABASE_ANON_KEY:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Password reset email delivery requires Supabase Auth configuration.",
            )
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    f"{settings.SUPABASE_URL.rstrip('/')}/auth/v1/recover",
                    headers={
                        "apikey": settings.SUPABASE_ANON_KEY,
                        "Content-Type": "application/json",
                    },
                    json={"email": email.lower().strip()},
                )
                if resp.status_code >= 500:
                    raise HTTPException(
                        status_code=status.HTTP_502_BAD_GATEWAY,
                        detail="Authentication provider failed to process password recovery.",
                    )
        except HTTPException:
            raise
        except Exception as exc:
            logger.warning(f"Supabase password recovery request error: {exc}")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Unable to reach authentication provider for password recovery.",
            ) from exc

        return {
            "status": "accepted",
            "message": "If an account exists for that email, recovery instructions have been dispatched.",
        }

    async def get_user_profile(self, user: User) -> UserResponse:
        if "saved_services" in user.__dict__:
            saved_ids = [s.service_id for s in user.saved_services]
        else:
            saved_ids = await self.user_repo.get_saved_service_ids(user.id)
        return UserResponse(
            id=user.id,
            name=user.name,
            email=user.email,
            role=user.role,
            auth_provider=user.auth_provider,
            avatar_url=user.avatar_url,
            phone=user.phone,
            state=user.state,
            is_active=user.is_active,
            saved_service_ids=saved_ids,
            last_login_at=user.last_login_at,
            created_at=user.created_at,
        )
