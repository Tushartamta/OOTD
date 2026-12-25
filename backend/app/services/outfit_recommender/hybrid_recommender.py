import json
import logging
import re

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import WardrobeItem
from app.schemas import OutfitRecommendation, WeatherSummary
from app.services.outfit_engine import recommend_outfits
from app.services.outfit_recommender.base import OutfitRecommender
from app.services.outfit_recommender.validation import build_recommendation, validate_outfit_ids

logger = logging.getLogger(__name__)

RANK_PROMPT = """You rank outfit combinations for today.

Occasion formality: {occasion}/5. Weather: {temp_c:.0f}°C, {description}.

Candidate outfits (JSON):
{candidates_json}

Pick the best {limit} in order. You may adjust scores. Use only provided item_ids.

Reply with ONLY JSON:
{{"outfits":[{{"item_ids":[...],"score":0-100,"reason":"one short sentence"}}]}}"""


class HybridOutfitRecommender(OutfitRecommender):
    """Rules generate candidates; Ollama re-ranks and writes reasons."""

    async def recommend(
        self,
        db: Session,
        *,
        weather: WeatherSummary,
        occasion_formality: int,
        limit: int = 3,
    ) -> list[OutfitRecommendation]:
        candidates = recommend_outfits(
            db,
            weather=weather,
            occasion_formality=occasion_formality,
            limit=min(12, max(limit * 4, 8)),
        )
        if not candidates:
            return []

        all_ids = {p.id for c in candidates for p in c.pieces}
        db_items = db.scalars(
            select(WardrobeItem).where(WardrobeItem.id.in_(all_ids))
        ).all()
        by_id = {i.id: i for i in db_items}

        candidates_json = json.dumps(
            [
                {
                    "item_ids": [p.id for p in c.pieces],
                    "rule_score": c.score,
                    "pieces": [
                        {
                            "id": p.id,
                            "slot": p.slot,
                            "type": p.type,
                            "color": p.color,
                            "formality": p.formality,
                        }
                        for p in c.pieces
                    ],
                }
                for c in candidates
            ],
            indent=0,
        )

        try:
            settings = get_settings()
            model = settings.ollama_text_model or settings.ollama_vision_model
            prompt = RANK_PROMPT.format(
                occasion=occasion_formality,
                temp_c=weather.temp_c,
                description=weather.description,
                candidates_json=candidates_json,
                limit=limit,
            )
            url = f"{settings.ollama_base_url.rstrip('/')}/api/generate"
            async with httpx.AsyncClient(timeout=180.0) as client:
                resp = await client.post(
                    url,
                    json={"model": model, "prompt": prompt, "stream": False},
                )
                resp.raise_for_status()
                text = resp.json().get("response", "")

            match = re.search(r"\{.*\}", text, re.DOTALL)
            if not match:
                raise ValueError("no JSON")

            outfits = json.loads(match.group()).get("outfits", [])
            results: list[OutfitRecommendation] = []
            seen: set[str] = set()
            for entry in outfits:
                item_ids = [int(x) for x in entry.get("item_ids", [])]
                pieces = validate_outfit_ids(item_ids, by_id)
                if not pieces:
                    continue
                raw_score = float(entry.get("score", 70))
                score = raw_score / 100.0 if raw_score > 1 else raw_score
                reason = str(entry.get("reason", "")).strip() or "AI ranked pick."
                if not reason.startswith("AI:"):
                    reason = f"AI: {reason}"
                rec = build_recommendation(pieces, score, reason)
                if rec.outfit_key in seen:
                    continue
                seen.add(rec.outfit_key)
                results.append(rec)
                if len(results) >= limit:
                    return results
        except Exception as exc:
            logger.warning("Hybrid rank failed, using rule order: %s", exc)

        return candidates[:limit]