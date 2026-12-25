import json
import logging
import re

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import WardrobeItem
from app.schemas import OutfitRecommendation, WeatherSummary
from app.services.outfit_engine import _warmth_ok
from app.services.outfit_recommender.base import OutfitRecommender
from app.services.outfit_recommender.rules_recommender import RulesOutfitRecommender
from app.services.outfit_recommender.validation import build_recommendation, validate_outfit_ids

logger = logging.getLogger(__name__)

PROMPT = """You are a personal stylist. Build complete outfits ONLY from the wardrobe list below.

Wardrobe (JSON array):
{wardrobe_json}

Context:
- Weather: {temp_c:.0f}°C, {description}, needed warmth {needed_warmth}/5 (1=light, 5=heavy)
- Occasion formality: {occasion}/5 (1=very casual, 5=formal)

Rules:
- Each outfit: exactly one top, one bottom, one shoes (use item id values)
- Only use ids from the list; skip items in_laundry=true
- Prefer color harmony, formality matching the occasion, and weather-appropriate warmth
- Return up to {limit} outfits, best first

Reply with ONLY valid JSON, no markdown:
{{"outfits":[{{"item_ids":[<top_id>,<bottom_id>,<shoes_id>],"score":0-100,"reason":"one short sentence"}}]}}"""


class OllamaOutfitRecommender(OutfitRecommender):
    async def recommend(
        self,
        db: Session,
        *,
        weather: WeatherSummary,
        occasion_formality: int,
        limit: int = 3,
    ) -> list[OutfitRecommendation]:
        items = db.scalars(
            select(WardrobeItem).where(WardrobeItem.in_laundry.is_(False))
        ).all()
        by_id = {i.id: i for i in items}

        wardrobe_payload: list[dict] = []
        for i in items:
            if i.slot == "top" and not _warmth_ok(i, weather.needed_warmth):
                continue
            wardrobe_payload.append(
                {
                    "id": i.id,
                    "slot": i.slot,
                    "type": i.type,
                    "color": i.color,
                    "pattern": i.pattern,
                    "formality": i.formality,
                    "warmth": i.warmth,
                }
            )

        if not any(i.slot == "top" for i in items):
            return []
        if not any(i.slot == "bottom" for i in items):
            return []
        if not any(i.slot == "shoes" for i in items):
            return []

        try:
            raw = await self._ask_ollama(
                wardrobe_json=json.dumps(wardrobe_payload, indent=0),
                temp_c=weather.temp_c,
                description=weather.description,
                needed_warmth=weather.needed_warmth,
                occasion=occasion_formality,
                limit=limit,
            )
            recs = self._parse_response(raw, by_id, limit)
            if recs:
                logger.info(
                    "ollama_outfits_ok count=%s wardrobe_items=%s",
                    len(recs),
                    len(wardrobe_payload),
                )
                return recs
            logger.warning(
                "ollama_outfits_empty wardrobe_items=%s raw_preview=%s",
                len(wardrobe_payload),
                raw[:400].replace("\n", " "),
            )
        except Exception as exc:
            logger.exception("Ollama outfit recommend failed, using rules: %s", exc)

        logger.info("outfit_fallback provider=rules")
        return await RulesOutfitRecommender().recommend(
            db,
            weather=weather,
            occasion_formality=occasion_formality,
            limit=limit,
        )

    async def _ask_ollama(self, **prompt_vars: object) -> str:
        settings = get_settings()
        model = settings.ollama_text_model or settings.ollama_vision_model
        prompt = PROMPT.format(**prompt_vars)
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
        }
        url = f"{settings.ollama_base_url.rstrip('/')}/api/generate"
        async with httpx.AsyncClient(timeout=180.0) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            return resp.json().get("response", "")

    def _parse_response(
        self,
        text: str,
        by_id: dict[int, WardrobeItem],
        limit: int,
    ) -> list[OutfitRecommendation]:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if not match:
            raise ValueError(f"Ollama returned non-JSON: {text[:300]}")

        data = json.loads(match.group())
        outfits = data.get("outfits") or data.get("recommendations") or []
        results: list[OutfitRecommendation] = []
        seen_keys: set[str] = set()

        for entry in outfits:
            ids_raw = entry.get("item_ids") or entry.get("items") or []
            item_ids = [int(x) for x in ids_raw]
            pieces = validate_outfit_ids(item_ids, by_id)
            if not pieces:
                continue

            raw_score = float(entry.get("score", 70))
            score = raw_score / 100.0 if raw_score > 1 else raw_score
            reason = str(entry.get("reason") or "Styled for today's occasion and weather.").strip()
            if not reason.startswith("AI:"):
                reason = f"AI: {reason}"

            rec = build_recommendation(pieces, score, reason)
            if rec.outfit_key in seen_keys:
                continue
            seen_keys.add(rec.outfit_key)
            results.append(rec)
            if len(results) >= limit:
                break

        return results