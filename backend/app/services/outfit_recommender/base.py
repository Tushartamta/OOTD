from abc import ABC, abstractmethod

from sqlalchemy.orm import Session

from app.config import get_settings
from app.schemas import OutfitRecommendation, WeatherSummary


class OutfitRecommender(ABC):
    @abstractmethod
    async def recommend(
        self,
        db: Session,
        *,
        weather: WeatherSummary,
        occasion_formality: int,
        limit: int = 3,
    ) -> list[OutfitRecommendation]:
        raise NotImplementedError


def get_outfit_recommender() -> OutfitRecommender:
    provider = get_settings().outfit_provider.lower()
    if provider == "ollama":
        from app.services.outfit_recommender.ollama_recommender import OllamaOutfitRecommender

        return OllamaOutfitRecommender()
    if provider == "hybrid":
        from app.services.outfit_recommender.hybrid_recommender import HybridOutfitRecommender

        return HybridOutfitRecommender()
    from app.services.outfit_recommender.rules_recommender import RulesOutfitRecommender

    return RulesOutfitRecommender()