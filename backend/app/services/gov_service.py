import uuid
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.service import GovernmentService
from app.models.user import User
from app.repositories.audit_repository import AuditRepository
from app.repositories.service_repository import ServiceRepository
from app.schemas.service import (
    ApplicationStepSchema,
    FAQSchema,
    ServiceCreate,
    ServiceGuidanceResponse,
    ServiceResponse,
    ServiceUpdate,
)


class GovService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = ServiceRepository(db)
        self.audit_repo = AuditRepository(db)

    def _to_response(self, s: GovernmentService) -> ServiceResponse:
        return ServiceResponse(
            id=s.id,
            title=s.title,
            code=s.code,
            category=s.category,
            short_description=s.short_description,
            full_description=s.full_description,
            eligibility=s.eligibility or [],
            required_documents=s.required_documents or [],
            required_documents_count=s.required_documents_count,
            processing_time=s.processing_time,
            fee=s.fee,
            official_portal_url=s.official_portal_url,
            official_portal_name=s.official_portal_name,
            icon_name=s.icon_name,
            is_popular=s.is_popular,
            is_active=s.is_active,
            steps=[
                ApplicationStepSchema(
                    step_number=step.step_number,
                    title=step.title,
                    description=step.description,
                )
                for step in (s.steps or [])
            ],
            faqs=[
                FAQSchema(question=faq.question, answer=faq.answer)
                for faq in (s.faqs or [])
            ],
            created_at=s.created_at,
            updated_at=s.updated_at,
        )

    async def get_services(
        self,
        query: Optional[str] = None,
        category: Optional[str] = None,
        active_only: bool = True,
        skip: int = 0,
        limit: int = 50,
        sort_by: str = "popular",
    ) -> List[ServiceResponse]:
        services = await self.repo.search(
            query=query,
            category=category,
            active_only=active_only,
            skip=skip,
            limit=limit,
            sort_by=sort_by,
        )
        return [self._to_response(s) for s in services]

    async def get_service_by_id(self, service_id: str) -> ServiceResponse:
        service = await self.repo.get_by_id(service_id)
        if not service:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Government service with ID '{service_id}' not found.",
            )
        return self._to_response(service)

    async def get_categories(self) -> List[str]:
        return await self.repo.get_categories()

    async def get_guidance(self, service_id: str) -> ServiceGuidanceResponse:
        service = await self.repo.get_by_id(service_id)
        if not service:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Government service with ID '{service_id}' not found.",
            )

        return ServiceGuidanceResponse(
            service_id=service.id,
            title=service.title,
            eligibility=service.eligibility or [],
            steps=[
                ApplicationStepSchema(
                    step_number=step.step_number,
                    title=step.title,
                    description=step.description,
                )
                for step in (service.steps or [])
            ],
            fee=service.fee,
            processing_time=service.processing_time,
            official_portal_url=service.official_portal_url,
            official_portal_name=service.official_portal_name,
            disclaimer=(
                "Guidance is based on verified official guidelines. Always confirm current rules "
                "on the official government portal before making financial or legal commitments."
            ),
        )

    async def create_service(
        self,
        data: ServiceCreate,
        admin_user: User,
        ip_address: Optional[str] = None,
    ) -> ServiceResponse:
        existing_code = await self.repo.get_by_code(data.code)
        if existing_code:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"A service with code '{data.code}' already exists.",
            )

        service_id = data.id or f"srv-{uuid.uuid4().hex[:8]}"
        existing_id = await self.repo.get_by_id(service_id)
        if existing_id:
            service_id = f"{service_id}-{uuid.uuid4().hex[:4]}"

        service_dict = data.model_dump(exclude={"steps", "faqs", "id"})
        service_dict["id"] = service_id
        service_dict["category"] = service_dict["category"].lower().strip()
        service_dict["required_documents_count"] = len(data.required_documents or [])

        steps_data = [s.model_dump() for s in data.steps]
        faqs_data = [f.model_dump() for f in data.faqs]

        created = await self.repo.create_service(service_dict, steps_data, faqs_data)

        await self.audit_repo.log_action(
            admin_id=admin_user.id,
            admin_email=admin_user.email,
            action="CREATE",
            entity_type="SERVICE",
            entity_id=service_id,
            details={"title": data.title, "code": data.code},
            ip_address=ip_address,
        )
        await self.db.commit()
        return self._to_response(created)

    async def update_service(
        self,
        service_id: str,
        data: ServiceUpdate,
        admin_user: User,
        ip_address: Optional[str] = None,
    ) -> ServiceResponse:
        service = await self.repo.get_by_id(service_id)
        if not service:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Service with ID '{service_id}' not found.",
            )

        update_dict = data.model_dump(exclude_unset=True, exclude={"steps", "faqs"})
        if "code" in update_dict and update_dict["code"] and update_dict["code"] != service.code:
            conflict = await self.repo.get_by_code(update_dict["code"])
            if conflict and conflict.id != service_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"A service with code '{update_dict['code']}' already exists.",
                )
        if "category" in update_dict and update_dict["category"]:
            update_dict["category"] = update_dict["category"].lower().strip()
        if "required_documents" in update_dict and update_dict["required_documents"] is not None:
            update_dict["required_documents_count"] = len(update_dict["required_documents"])

        steps_data = [s.model_dump() for s in data.steps] if data.steps is not None else None
        faqs_data = [f.model_dump() for f in data.faqs] if data.faqs is not None else None

        updated = await self.repo.update_service(service, update_dict, steps_data, faqs_data)

        await self.audit_repo.log_action(
            admin_id=admin_user.id,
            admin_email=admin_user.email,
            action="UPDATE",
            entity_type="SERVICE",
            entity_id=service_id,
            details={"updated_fields": list(update_dict.keys())},
            ip_address=ip_address,
        )
        await self.db.commit()
        return self._to_response(updated)

    async def delete_service(
        self,
        service_id: str,
        admin_user: User,
        ip_address: Optional[str] = None,
    ) -> bool:
        service = await self.repo.get_by_id(service_id)
        if not service:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Service with ID '{service_id}' not found.",
            )

        deleted_title = service.title
        success = await self.repo.delete_service(service)

        await self.audit_repo.log_action(
            admin_id=admin_user.id,
            admin_email=admin_user.email,
            action="DELETE",
            entity_type="SERVICE",
            entity_id=service_id,
            details={"deleted_title": deleted_title},
            ip_address=ip_address,
        )
        await self.db.commit()
        return success
