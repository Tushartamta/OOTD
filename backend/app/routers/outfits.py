import logging
import time
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import OutfitFeedback, WardrobeItem, WearLog
from app.schemas import FeedbackCreate, OutfitRecommendation, TodayRequest, WeatherSummary
from app.services.outfit_recommender import get_outfit_recommender
from app.services.weather import fetch_weather

router = APIRouter(prefix="/outfits", tags=["outfits"])
logger = logging.getLogger("app.outfits")


class TodayResponse(BaseModel):
    weather: WeatherSummary
    recommendations: list[OutfitRecommendation]


@router.post("/today", response_model=TodayResponse)
async def today_outfits(
    body: TodayRequest,
    db: Session = Depends(get_db),
) -> TodayResponse:
    settings = get_settings()
    logger.info(
        "today_start provider=%s occasion_formality=%s lat=%s lon=%s",
        settings.outfit_provider,
        body.occasion_formality,
        body.lat,
        body.lon,
    )
    started = time.perf_counter()
    weather = await fetch_weather(body.lat, body.lon)
    logger.info(
        "today_weather temp_c=%.1f needed_warmth=%s description=%s",
        weather.temp_c,
        weather.needed_warmth,
        weather.description,
    )
    recommender = get_outfit_recommender()
    recs = await recommender.recommend(
        db,
        weather=weather,
        occasion_formality=body.occasion_formality,
    )
    duration_ms = (time.perf_counter() - started) * 1000
    outfit_keys = [r.outfit_key for r in recs]
    logger.info(
        "today_done provider=%s recommender=%s count=%s duration_ms=%.1f keys=%s",
        settings.outfit_provider,
        type(recommender).__name__,
        len(recs),
        duration_ms,
        outfit_keys,
    )
    for i, rec in enumerate(recs):
        logger.info(
            "today_outfit rank=%s key=%s score=%s reason=%s piece_ids=%s",
            i + 1,
            rec.outfit_key,
            rec.score,
            rec.reason[:200],
            [p.id for p in rec.pieces],
        )
    return TodayResponse(weather=weather, recommendations=recs)


@router.post("/feedback", status_code=204)
def outfit_feedback(payload: FeedbackCreate, db: Session = Depends(get_db)) -> None:
    logger.info(
        "outfit_feedback outfit_key=%s liked=%s",
        payload.outfit_key,
        payload.liked,
    )
    db.add(OutfitFeedback(outfit_key=payload.outfit_key, liked=payload.liked))
    db.commit()


@router.post("/wear/{outfit_key}", status_code=204)
def mark_worn(outfit_key: str, db: Session = Depends(get_db)) -> None:
    logger.info("outfit_worn outfit_key=%s", outfit_key)
    db.add(WearLog(outfit_key=outfit_key))
    ids = [int(x) for x in outfit_key.split("-") if x.isdigit()]
    if ids:
        items = db.scalars(select(WardrobeItem).where(WardrobeItem.id.in_(ids))).all()
        now = datetime.now(timezone.utc)
        for item in items:
            item.last_worn_at = now
    db.commit()