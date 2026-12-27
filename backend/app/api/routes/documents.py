from typing import List, Optional
from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_admin_user, get_db
from app.models.user import User
from app.schemas.document import DocumentCreate, DocumentResponse, DocumentUpdate
from app.services.document_service import DocumentService

router = APIRouter(prefix="/documents", tags=["Document Requirements"])


@router.get(
    "",
    response_model=List[DocumentResponse],
    summary="List all government document requirements and guidelines",
)
async def list_documents(
    q: Optional[str] = Query(None, description="Search keyword in document name or description"),
    category: Optional[str] = Query(None, description="Document category filter (identity, address, dob, income)"),
    active_only: bool = Query(True, description="Filter only active documents"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    service = DocumentService(db)
    return await service.get_documents(
        query=q,
        category=category,
        active_only=active_only,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
    summary="Get single document specification and acceptable proofs",
)
async def get_document(
    document_id: str,
    db: AsyncSession = Depends(get_db),
):
    service = DocumentService(db)
    return await service.get_document_by_id(document_id)


@router.post(
    "",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new document requirement item (Admin only)",
)
async def create_document(
    data: DocumentCreate,
    request: Request,
    admin_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    service = DocumentService(db)
    ip = request.client.host if request.client else None
    return await service.create_document(data, admin_user, ip)


@router.put(
    "/{document_id}",
    response_model=DocumentResponse,
    summary="Update document requirement item (Admin only)",
)
async def update_document(
    document_id: str,
    data: DocumentUpdate,
    request: Request,
    admin_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    service = DocumentService(db)
    ip = request.client.host if request.client else None
    return await service.update_document(document_id, data, admin_user, ip)


@router.delete(
    "/{document_id}",
    summary="Delete document requirement item (Admin only)",
)
async def delete_document(
    document_id: str,
    request: Request,
    admin_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    service = DocumentService(db)
    ip = request.client.host if request.client else None
    await service.delete_document(document_id, admin_user, ip)
    return {"status": "success", "message": f"Document '{document_id}' successfully deleted."}
