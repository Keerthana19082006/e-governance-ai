from datetime import datetime, timezone
from typing import TYPE_CHECKING, List, Optional
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.document import DocumentItem


def get_utc_now() -> datetime:
    return datetime.now(timezone.utc)


class GovernmentService(Base):
    __tablename__ = "government_services"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    title: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    short_description: Mapped[str] = mapped_column(Text, nullable=False)
    full_description: Mapped[str] = mapped_column(Text, nullable=False)
    eligibility: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    required_documents: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    required_documents_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    processing_time: Mapped[str] = mapped_column(String(128), nullable=False)
    fee: Mapped[str] = mapped_column(String(128), nullable=False)
    official_portal_url: Mapped[str] = mapped_column(String(512), nullable=False)
    official_portal_name: Mapped[str] = mapped_column(String(255), nullable=False)
    icon_name: Mapped[str] = mapped_column(String(64), default="FileText", nullable=False)
    is_popular: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=get_utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now, nullable=False
    )

    steps: Mapped[List["ApplicationStep"]] = relationship(
        "ApplicationStep",
        back_populates="service",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="ApplicationStep.step_number",
    )
    faqs: Mapped[List["ServiceFAQ"]] = relationship(
        "ServiceFAQ",
        back_populates="service",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    document_links: Mapped[List["ServiceDocument"]] = relationship(
        "ServiceDocument",
        back_populates="service",
        cascade="all, delete-orphan",
        lazy="selectin",
    )


class ApplicationStep(Base):
    __tablename__ = "application_steps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    service_id: Mapped[str] = mapped_column(
        String(128),
        ForeignKey("government_services.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    step_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    service: Mapped["GovernmentService"] = relationship("GovernmentService", back_populates="steps")


class ServiceFAQ(Base):
    __tablename__ = "service_faqs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    service_id: Mapped[str] = mapped_column(
        String(128),
        ForeignKey("government_services.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    question: Mapped[str] = mapped_column(String(512), nullable=False)
    answer: Mapped[str] = mapped_column(Text, nullable=False)

    service: Mapped["GovernmentService"] = relationship("GovernmentService", back_populates="faqs")


class ServiceDocument(Base):
    __tablename__ = "service_documents"

    service_id: Mapped[str] = mapped_column(
        String(128),
        ForeignKey("government_services.id", ondelete="CASCADE"),
        primary_key=True,
    )
    document_id: Mapped[str] = mapped_column(
        String(128),
        ForeignKey("documents.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    )
    is_mandatory: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=get_utc_now, nullable=False
    )

    service: Mapped["GovernmentService"] = relationship(
        "GovernmentService", back_populates="document_links"
    )
    document: Mapped["DocumentItem"] = relationship(
        "DocumentItem", back_populates="service_links"
    )
