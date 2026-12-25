from __future__ import annotations

from datetime import datetime, timezone
from itertools import product

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import OutfitFeedback, WardrobeItem
from app.schemas import OutfitPieceOut, OutfitRecommendation, WeatherSummary

NEUTRALS = {
    "black",
    "white",
    "grey",
    "gray",
    "beige",
    "cream",
    "navy",
    "brown",
    "tan",
    "charcoal",
    "denim",
    "khaki",
}

COMPLEMENTS: set[frozenset[str]] = {
    frozenset({"navy", "white"}),
    frozenset({"black", "white"}),
    frozenset({"brown", "cream"}),
    frozenset({"denim", "white"}),
    frozenset({"navy", "beige"}),
}


def _color_score(a: str, b: str) -> float:
    ca, cb = a.lower().strip(), b.lower().strip()
    if ca == cb:
        return 0.6
    if ca in NEUTRALS or cb in NEUTRALS:
        return 0.85
    if frozenset({ca, cb}) in COMPLEMENTS:
        return 0.9
    return 0.5


def _formality_score(*levels: int, target: int) -> float:
    spread = max(abs(l - target) for l in levels)
    return max(0.0, 1.0 - spread * 0.22)


def _recency_score(item: WardrobeItem) -> float:
    if not item.last_worn_at:
        return 1.0
    days = (datetime.now(timezone.utc) - item.last_worn_at).days
    if days >= 14:
        return 1.0
    if days >= 7:
        return 0.85
    if days >= 3:
        return 0.65
    return 0.4


def _warmth_ok(item: WardrobeItem, needed: int) -> bool:
    return item.warmth >= needed - 1


def _feedback_bonus(db: Session, outfit_key: str) -> float:
    likes = db.scalars(select(OutfitFeedback).where(OutfitFeedback.outfit_key == outfit_key)).all()
    if not likes:
        return 0.0
    score = sum(1 if f.liked else -1 for f in likes)
    return max(-0.15, min(0.15, score * 0.05))


def _piece_out(item: WardrobeItem) -> OutfitPieceOut:
    image_url = f"/uploads/{item.image_path}" if item.image_path else None
    return OutfitPieceOut(
        id=item.id,
        slot=item.slot,
        type=item.type,
        color=item.color,
        formality=item.formality,
        image_url=image_url,
    )


def _reason(weather: WeatherSummary, occasion: int, pieces: list[WardrobeItem]) -> str:
    colors = ", ".join(dict.fromkeys(p.color for p in pieces))
    return (
        f"Good for ~{weather.temp_c:.0f}°C ({weather.description.lower()}), "
        f"formality {occasion}/5 — {colors} palette with rotation-friendly picks."
    )


def recommend_outfits(
    db: Session,
    *,
    weather: WeatherSummary,
    occasion_formality: int,
    limit: int = 3,
) -> list[OutfitRecommendation]:
    items = db.scalars(
        select(WardrobeItem).where(WardrobeItem.in_laundry.is_(False))
    ).all()

    tops = [i for i in items if i.slot == "top" and _warmth_ok(i, weather.needed_warmth)]
    bottoms = [i for i in items if i.slot == "bottom"]
    shoes = [i for i in items if i.slot == "shoes"]
    outerwear = [
        i
        for i in items
        if i.slot == "outerwear" and i.warmth >= weather.needed_warmth
    ]

    if not tops or not bottoms or not shoes:
        return []

    candidates: list[tuple[float, list[WardrobeItem], str]] = []

    for top, bottom, shoe in product(tops, bottoms, shoes):
        pieces: list[WardrobeItem] = [top, bottom, shoe]
        if weather.needed_warmth >= 4 and outerwear:
            best_outer = max(outerwear, key=lambda o: o.warmth)
            pieces.append(best_outer)

        if any(abs(p.formality - occasion_formality) > 2 for p in pieces[:3]):
            continue

        color_part = (
            _color_score(top.color, bottom.color)
            + _color_score(top.color, shoe.color)
            + _color_score(bottom.color, shoe.color)
        ) / 3.0
        form_part = _formality_score(
            top.formality, bottom.formality, shoe.formality, target=occasion_formality
        )
        wear_part = sum(_recency_score(p) for p in pieces[:3]) / 3.0

        outfit_key = "-".join(str(p.id) for p in sorted(pieces[:3], key=lambda x: x.id))
        fb = _feedback_bonus(db, outfit_key)

        score = color_part * 0.4 + form_part * 0.35 + wear_part * 0.25 + fb
        candidates.append((score, pieces, outfit_key))

    candidates.sort(key=lambda c: c[0], reverse=True)
    seen_keys: set[str] = set()
    results: list[OutfitRecommendation] = []

    for score, pieces, outfit_key in candidates:
        if outfit_key in seen_keys:
            continue
        seen_keys.add(outfit_key)
        results.append(
            OutfitRecommendation(
                outfit_key=outfit_key,
                score=round(score, 3),
                reason=_reason(weather, occasion_formality, pieces),
                pieces=[_piece_out(p) for p in pieces],
            )
        )
        if len(results) >= limit:
            break

    return results