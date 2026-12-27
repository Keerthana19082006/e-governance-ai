from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user, get_db
from app.core.security import get_password_hash
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import UserResponse
from app.schemas.user import SavedServicesResponse, UserProfileUpdate
from app.services.auth_service import AuthService

router = APIRouter(prefix="/users", tags=["Users"])


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user profile with saved services",
)
async def get_current_user_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    auth_service = AuthService(db)
    return await auth_service.get_user_profile(current_user)


@router.put(
    "/me",
    response_model=UserResponse,
    summary="Update current user profile information",
)
async def update_current_user_profile(
    data: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user_repo = UserRepository(db)
    update_data = {}
    if data.name:
        update_data["name"] = data.name.strip()
    if data.phone is not None:
        update_data["phone"] = data.phone.strip() or None
    if data.state is not None:
        update_data["state"] = data.state.strip() or None
    if data.password:
        update_data["hashed_password"] = get_password_hash(data.password)

    updated_user = await user_repo.update_user(current_user, update_data)
    await db.commit()
    auth_service = AuthService(db)
    return await auth_service.get_user_profile(updated_user)


@router.get(
    "/saved-services",
    response_model=SavedServicesResponse,
    summary="Get user's bookmarked government services",
)
async def get_saved_services(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user_repo = UserRepository(db)
    ids = await user_repo.get_saved_service_ids(current_user.id)
    return SavedServicesResponse(saved_service_ids=ids)


@router.post(
    "/saved-services/{service_id}",
    response_model=SavedServicesResponse,
    summary="Add a service to user bookmarks",
)
async def add_saved_service(
    service_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user_repo = UserRepository(db)
    if not await user_repo.service_exists(service_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Government service '{service_id}' does not exist.",
        )
    await user_repo.add_saved_service(current_user.id, service_id)
    await db.commit()
    ids = await user_repo.get_saved_service_ids(current_user.id)
    return SavedServicesResponse(saved_service_ids=ids)


@router.delete(
    "/saved-services/{service_id}",
    response_model=SavedServicesResponse,
    summary="Remove a service from user bookmarks",
)
async def remove_saved_service(
    service_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user_repo = UserRepository(db)
    await user_repo.remove_saved_service(current_user.id, service_id)
    await db.commit()
    ids = await user_repo.get_saved_service_ids(current_user.id)
    return SavedServicesResponse(saved_service_ids=ids)
