from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class WardrobeItem(Base):
    __tablename__ = "wardrobe_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    image_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    type: Mapped[str] = mapped_column(String(64), default="unknown")
    slot: Mapped[str] = mapped_column(String(32), index=True)
    color: Mapped[str] = mapped_column(String(64), default="unknown")
    pattern: Mapped[str] = mapped_column(String(64), default="solid")
    formality: Mapped[int] = mapped_column(Integer, default=3)
    warmth: Mapped[int] = mapped_column(Integer, default=2)
    in_laundry: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_worn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    feedback: Mapped[list["OutfitFeedback"]] = relationship(back_populates="item")


class OutfitFeedback(Base):
    __tablename__ = "outfit_feedback"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    item_id: Mapped[int | None] = mapped_column(ForeignKey("wardrobe_items.id"), nullable=True)
    outfit_key: Mapped[str] = mapped_column(String(255), index=True)
    liked: Mapped[bool] = mapped_column(Boolean)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    item: Mapped[WardrobeItem | None] = relationship(back_populates="feedback")


class WearLog(Base):
    __tablename__ = "wear_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    outfit_key: Mapped[str] = mapped_column(String(255), index=True)
    worn_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())