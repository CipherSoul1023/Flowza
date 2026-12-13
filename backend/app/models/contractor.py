import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, Boolean, ForeignKey, Float, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Contractor(Base):
    __tablename__ = "contractors"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), nullable=False, unique=True)
    org_id: Mapped[str] = mapped_column(String, ForeignKey("organizations.id"), nullable=False)
    business_name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str] = mapped_column(String(50), nullable=False)
    bio: Mapped[str] = mapped_column(Text, nullable=True)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True)
    is_approved: Mapped[bool] = mapped_column(Boolean, default=False)
    avg_response_minutes: Mapped[float] = mapped_column(Float, nullable=True)
    completion_rate: Mapped[float] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship("User", back_populates="contractor_profile")
    trades: Mapped[list["ContractorTrade"]] = relationship("ContractorTrade", back_populates="contractor")
    service_areas: Mapped[list["ContractorServiceArea"]] = relationship("ContractorServiceArea", back_populates="contractor")
    job_offers: Mapped[list["JobOffer"]] = relationship("JobOffer", back_populates="contractor")


class ContractorTrade(Base):
    __tablename__ = "contractor_trades"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    contractor_id: Mapped[str] = mapped_column(String, ForeignKey("contractors.id"), nullable=False)
    trade: Mapped[str] = mapped_column(String(100), nullable=False)

    contractor: Mapped["Contractor"] = relationship("Contractor", back_populates="trades")


class ContractorServiceArea(Base):
    __tablename__ = "contractor_service_areas"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    contractor_id: Mapped[str] = mapped_column(String, ForeignKey("contractors.id"), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)

    contractor: Mapped["Contractor"] = relationship("Contractor", back_populates="service_areas")
