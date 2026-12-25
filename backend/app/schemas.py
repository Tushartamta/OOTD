from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


Slot = Literal["top", "bottom", "shoes", "outerwear", "accessory"]


class ItemTags(BaseModel):
    type: str = "unknown"
    slot: Slot
    color: str = "unknown"
    pattern: str = "solid"
    formality: int = Field(default=3, ge=1, le=5)
    warmth: int = Field(default=2, ge=1, le=5)


class WardrobeItemCreate(BaseModel):
    tags: ItemTags
    in_laundry: bool = False
    notes: str | None = None


class WardrobeItemUpdate(BaseModel):
    type: str | None = None
    slot: Slot | None = None
    color: str | None = None
    pattern: str | None = None
    formality: int | None = Field(default=None, ge=1, le=5)
    warmth: int | None = Field(default=None, ge=1, le=5)
    in_laundry: bool | None = None
    notes: str | None = None


class WardrobeItemOut(BaseModel):
    id: int
    image_url: str | None
    type: str
    slot: str
    color: str
    pattern: str
    formality: int
    warmth: int
    in_laundry: bool
    notes: str | None
    last_worn_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class OutfitPieceOut(BaseModel):
    id: int
    slot: str
    type: str
    color: str
    formality: int
    image_url: str | None


class OutfitRecommendation(BaseModel):
    outfit_key: str
    score: float
    reason: str
    pieces: list[OutfitPieceOut]


class TodayRequest(BaseModel):
    occasion_formality: int = Field(default=3, ge=1, le=5, description="1=very casual, 5=formal")
    lat: float | None = None
    lon: float | None = None


class FeedbackCreate(BaseModel):
    outfit_key: str
    liked: bool


class WeatherSummary(BaseModel):
    temp_c: float
    description: str
    needed_warmth: int