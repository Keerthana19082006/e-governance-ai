import uuid
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.document import DocumentItem
from app.models.user import User
from app.repositories.audit_repository import AuditRepository
from app.repositories.document_repository import DocumentRepository
from app.repositories.service_repository import ServiceRepository
from app.schemas.document import DocumentCreate, DocumentResponse, DocumentUpdate


class DocumentService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = DocumentRepository(db)
        self.service_repo = ServiceRepository(db)
        self.audit_repo = AuditRepository(db)

    def _to_response(self, d: DocumentItem) -> DocumentResponse:
        linked_ids = [link.service_id for link in (d.service_links or [])]
        return DocumentResponse(
            id=d.id,
            name=d.name,
            category=d.category,
            description=d.description,
            acceptable_proofs=d.acceptable_proofs or [],
            instructions=d.instructions,
            services=d.services or [],
            service_ids=linked_ids,
            is_active=d.is_active,
            created_at=d.created_at,
            updated_at=d.updated_at,
        )

    async def get_documents(
        self,
        query: Optional[str] = None,
        category: Optional[str] = None,
        active_only: bool = True,
        skip: int = 0,
        limit: int = 100,
    ) -> List[DocumentResponse]:
        docs = await self.repo.get_all(
            active_only=active_only,
            category=category,
            query=query,
            skip=skip,
            limit=limit,
        )
        return [self._to_response(d) for d in docs]

    async def get_document_by_id(self, doc_id: str) -> DocumentResponse:
        doc = await self.repo.get_by_id(doc_id)
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Document with ID '{doc_id}' not found.",
            )
        return self._to_response(doc)

    async def get_documents_for_service(self, service_id_or_title: str) -> List[DocumentResponse]:
        service = await self.service_repo.get_by_id(service_id_or_title)
        if service:
            docs = await self.repo.get_for_service(service.id, service.title)
        else:
            docs = await self.repo.get_for_service(service_id_or_title, service_id_or_title)
        return [self._to_response(d) for d in docs]

    async def create_document(
        self,
        data: DocumentCreate,
        admin_user: User,
        ip_address: Optional[str] = None,
    ) -> DocumentResponse:
        doc_id = data.id or f"doc-{uuid.uuid4().hex[:8]}"
        existing = await self.repo.get_by_id(doc_id)
        if existing:
            doc_id = f"{doc_id}-{uuid.uuid4().hex[:4]}"

        doc_dict = data.model_dump(exclude={"id", "service_ids"})
        doc_dict["id"] = doc_id
        doc_dict["category"] = doc_dict["category"].lower().strip()

        created = await self.repo.create_document(doc_dict, service_ids=data.service_ids)

        await self.audit_repo.log_action(
            admin_id=admin_user.id,
            admin_email=admin_user.email,
            action="CREATE",
            entity_type="DOCUMENT",
            entity_id=doc_id,
            details={"name": data.name, "category": data.category},
            ip_address=ip_address,
        )
        await self.db.commit()
        return self._to_response(created)

    async def update_document(
        self,
        doc_id: str,
        data: DocumentUpdate,
        admin_user: User,
        ip_address: Optional[str] = None,
    ) -> DocumentResponse:
        doc = await self.repo.get_by_id(doc_id)
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Document with ID '{doc_id}' not found.",
            )

        update_dict = data.model_dump(exclude_unset=True, exclude={"service_ids"})
        if "category" in update_dict and update_dict["category"]:
            update_dict["category"] = update_dict["category"].lower().strip()

        updated = await self.repo.update_document(
            doc, update_dict, service_ids=data.service_ids
        )

        await self.audit_repo.log_action(
            admin_id=admin_user.id,
            admin_email=admin_user.email,
            action="UPDATE",
            entity_type="DOCUMENT",
            entity_id=doc_id,
            details={"updated_fields": list(update_dict.keys())},
            ip_address=ip_address,
        )
        await self.db.commit()
        return self._to_response(updated)

    async def delete_document(
        self,
        doc_id: str,
        admin_user: User,
        ip_address: Optional[str] = None,
    ) -> bool:
        doc = await self.repo.get_by_id(doc_id)
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Document with ID '{doc_id}' not found.",
            )

        deleted_name = doc.name
        success = await self.repo.delete_document(doc)

        await self.audit_repo.log_action(
            admin_id=admin_user.id,
            admin_email=admin_user.email,
            action="DELETE",
            entity_type="DOCUMENT",
            entity_id=doc_id,
            details={"deleted_name": deleted_name},
            ip_address=ip_address,
        )
        await self.db.commit()
        return success
