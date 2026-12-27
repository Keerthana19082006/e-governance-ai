from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.service import GovernmentService
from app.models.user import (
    RefreshToken,
    RevokedAccessToken,
    User,
    UserSavedService,
)
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self, db: AsyncSession):
        super().__init__(User, db)

    async def get_by_email(self, email: str) -> Optional[User]:
        stmt = select(User).where(func.lower(User.email) == email.lower().strip())
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def get_by_supabase_uid(self, supabase_uid: str) -> Optional[User]:
        stmt = select(User).where(User.supabase_uid == supabase_uid)
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def get_by_id(self, user_id: str) -> Optional[User]:
        stmt = select(User).where(User.id == user_id)
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def list_users(
        self,
        query: Optional[str] = None,
        role: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> List[User]:
        stmt = select(User)
        if role and role != "all":
            stmt = stmt.where(User.role == role.lower().strip())
        if query:
            q = f"%{query.lower().strip()}%"
            stmt = stmt.where(
                or_(
                    func.lower(User.name).like(q),
                    func.lower(User.email).like(q),
                    func.lower(func.coalesce(User.state, "")).like(q),
                )
            )
        stmt = stmt.order_by(User.created_at.desc()).offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def create_user(
        self,
        name: str,
        email: str,
        hashed_password: Optional[str] = None,
        role: str = "citizen",
        phone: Optional[str] = None,
        state: Optional[str] = None,
        supabase_uid: Optional[str] = None,
        auth_provider: str = "email",
        avatar_url: Optional[str] = None,
    ) -> User:
        user = User(
            name=name.strip(),
            email=email.lower().strip(),
            hashed_password=hashed_password,
            role=role,
            phone=phone.strip() if phone else None,
            state=state.strip() if state else None,
            supabase_uid=supabase_uid,
            auth_provider=auth_provider,
            avatar_url=avatar_url,
            is_active=True,
        )
        self.db.add(user)
        await self.db.flush()
        await self.db.refresh(user)
        return user

    async def update_user(self, user: User, update_data: dict) -> User:
        for field, value in update_data.items():
            if hasattr(user, field):
                setattr(user, field, value)
        await self.db.flush()
        await self.db.refresh(user)
        return user

    async def get_saved_service_ids(self, user_id: str) -> List[str]:
        stmt = select(UserSavedService.service_id).where(UserSavedService.user_id == user_id)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def service_exists(self, service_id: str) -> bool:
        stmt = select(GovernmentService.id).where(GovernmentService.id == service_id)
        result = await self.db.execute(stmt)
        return result.scalars().first() is not None

    async def add_saved_service(self, user_id: str, service_id: str) -> bool:
        stmt = select(UserSavedService).where(
            UserSavedService.user_id == user_id,
            UserSavedService.service_id == service_id,
        )
        result = await self.db.execute(stmt)
        if result.scalars().first():
            return False

        saved = UserSavedService(user_id=user_id, service_id=service_id)
        self.db.add(saved)
        await self.db.flush()
        return True

    async def remove_saved_service(self, user_id: str, service_id: str) -> bool:
        stmt = delete(UserSavedService).where(
            UserSavedService.user_id == user_id,
            UserSavedService.service_id == service_id,
        )
        res = await self.db.execute(stmt)
        await self.db.flush()
        return res.rowcount > 0

    async def count_users(self) -> int:
        stmt = select(func.count(User.id))
        result = await self.db.execute(stmt)
        return result.scalar() or 0

    async def count_active_admins(self) -> int:
        stmt = select(func.count(User.id)).where(
            User.role == "admin",
            User.is_active == True,
        )
        result = await self.db.execute(stmt)
        return result.scalar() or 0

    # --- Token lifecycle persistence ---

    async def create_refresh_token(
        self,
        user_id: str,
        jti: str,
        token_family: str,
        expires_at: datetime,
    ) -> RefreshToken:
        rt = RefreshToken(
            user_id=user_id,
            jti=jti,
            token_family=token_family,
            expires_at=expires_at,
        )
        self.db.add(rt)
        await self.db.flush()
        return rt

    async def get_refresh_token_by_jti(self, jti: str) -> Optional[RefreshToken]:
        stmt = select(RefreshToken).where(RefreshToken.jti == jti)
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def revoke_refresh_token(self, rt: RefreshToken) -> None:
        rt.revoked_at = datetime.now(timezone.utc)
        await self.db.flush()

    async def revoke_token_family(self, token_family: str) -> None:
        now = datetime.now(timezone.utc)
        stmt = (
            update(RefreshToken)
            .where(RefreshToken.token_family == token_family, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        await self.db.execute(stmt)
        await self.db.flush()

    async def revoke_all_user_refresh_tokens(self, user_id: str) -> None:
        now = datetime.now(timezone.utc)
        stmt = (
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        await self.db.execute(stmt)
        await self.db.flush()

    async def revoke_access_token_jti(
        self,
        jti: str,
        user_id: Optional[str],
        expires_at: datetime,
    ) -> None:
        existing = await self.db.execute(
            select(RevokedAccessToken).where(RevokedAccessToken.jti == jti)
        )
        if existing.scalars().first():
            return
        revoked = RevokedAccessToken(jti=jti, user_id=user_id, expires_at=expires_at)
        self.db.add(revoked)
        await self.db.flush()

    async def is_access_token_revoked(self, jti: str) -> bool:
        stmt = select(RevokedAccessToken.jti).where(RevokedAccessToken.jti == jti)
        result = await self.db.execute(stmt)
        return result.scalars().first() is not None
