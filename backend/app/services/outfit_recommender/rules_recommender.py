from sqlalchemy.orm import Session

from app.schemas import OutfitRecommendation, WeatherSummary
from app.services.outfit_engine import recommend_outfits
from app.services.outfit_recommender.base import OutfitRecommender


class RulesOutfitRecommender(OutfitRecommender):
    async def recommend(
        self,
        db: Session,
        *,
        weather: WeatherSummary,
        occasion_formality: int,
        limit: int = 3,
    ) -> list[OutfitRecommendation]:
        return recommend_outfits(
            db,
            weather=weather,
            occasion_formality=occasion_formality,
            limit=limit,
        )