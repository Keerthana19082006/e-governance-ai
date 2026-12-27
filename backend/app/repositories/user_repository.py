from typing import List, Optional
from sqlalchemy import func, select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User, UserSavedService
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self, db: AsyncSession):
        super().__init__(User, db)

    async def get_by_email(self, email: str) -> Optional[User]:
        stmt = select(User).where(func.lower(User.email) == email.lower().strip())
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def get_by_id(self, user_id: str) -> Optional[User]:
        stmt = select(User).where(User.id == user_id)
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def create_user(
        self,
        name: str,
        email: str,
        hashed_password: str,
        role: str = "citizen",
        phone: Optional[str] = None,
        state: Optional[str] = None,
    ) -> User:
        user = User(
            name=name.strip(),
            email=email.lower().strip(),
            hashed_password=hashed_password,
            role=role,
            phone=phone,
            state=state,
            is_active=True,
        )
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def update_user(self, user: User, update_data: dict) -> User:
        for field, value in update_data.items():
            if value is not None and hasattr(user, field):
                setattr(user, field, value)
        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def get_saved_service_ids(self, user_id: str) -> List[str]:
        stmt = select(UserSavedService.service_id).where(UserSavedService.user_id == user_id)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def add_saved_service(self, user_id: str, service_id: str) -> bool:
        stmt = select(UserSavedService).where(
            UserSavedService.user_id == user_id,
            UserSavedService.service_id == service_id,
        )
        result = await self.db.execute(stmt)
        if result.scalars().first():
            return False  # Already saved

        saved = UserSavedService(user_id=user_id, service_id=service_id)
        self.db.add(saved)
        await self.db.commit()
        return True

    async def remove_saved_service(self, user_id: str, service_id: str) -> bool:
        stmt = delete(UserSavedService).where(
            UserSavedService.user_id == user_id,
            UserSavedService.service_id == service_id,
        )
        res = await self.db.execute(stmt)
        await self.db.commit()
        return res.rowcount > 0

    async def count_users(self) -> int:
        stmt = select(func.count(User.id))
        result = await self.db.execute(stmt)
        return result.scalar() or 0
