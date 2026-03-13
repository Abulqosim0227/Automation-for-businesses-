import uuid
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

BUSINESS_TYPES = ("shop", "restaurant", "service", "other")
LANGUAGES = ("uz", "ru", "en")
SUBSCRIPTION_PLANS = ("free", "basic", "pro")


class Business(Base):
    __tablename__ = "businesses"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_telegram_id: Mapped[int] = mapped_column(
        BigInteger, unique=True, nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[str] = mapped_column(String(20), nullable=False, default="shop")
    language: Mapped[str] = mapped_column(String(2), nullable=False, default="ru")
    timezone: Mapped[str] = mapped_column(
        String(50), nullable=False, default="Asia/Tashkent"
    )
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="UZS")
    subscription_plan: Mapped[str] = mapped_column(
        String(10), nullable=False, default="free"
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        nullable=False, server_default=func.now(), onupdate=func.now()
    )

    products = relationship("Product", back_populates="business", lazy="selectin")
    customers = relationship("Customer", back_populates="business", lazy="selectin")
    transactions = relationship(
        "Transaction", back_populates="business", lazy="noload"
    )
    invoices = relationship("Invoice", back_populates="business", lazy="noload")
    contracts = relationship("Contract", back_populates="business", lazy="noload")
    ai_conversations = relationship(
        "AIConversation", back_populates="business", lazy="noload"
    )
    warehouses = relationship("Warehouse", back_populates="business", lazy="noload")
    staff_members = relationship("Staff", back_populates="business", lazy="noload")
