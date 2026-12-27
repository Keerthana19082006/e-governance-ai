from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy import Boolean, CheckConstraint, DateTime, Float, Index, JSON, String
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


def get_utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ServiceCenter(Base):
    __tablename__ = "service_centers"
    __table_args__ = (
        CheckConstraint("lat >= -90 AND lat <= 90", name="ck_service_centers_lat"),
        CheckConstraint("lng >= -180 AND lng <= 180", name="ck_service_centers_lng"),
        Index("ix_service_centers_lat_lng", "lat", "lng"),
        Index("ix_service_centers_city_state_type", "city", "state", "type"),
    )

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    address: Mapped[str] = mapped_column(String(512), nullable=False)
    city: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    state: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    pincode: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lng: Mapped[float] = mapped_column(Float, nullable=False)
    phone: Mapped[str] = mapped_column(String(64), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    opening_hours: Mapped[str] = mapped_column(String(128), nullable=False)
    working_days: Mapped[str] = mapped_column(String(128), nullable=False)
    services_offered: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=get_utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now, nullable=False
    )
