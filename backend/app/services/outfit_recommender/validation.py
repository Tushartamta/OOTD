from app.models import WardrobeItem
from app.schemas import OutfitRecommendation
from app.services.outfit_engine import _piece_out


def outfit_key_for_ids(item_ids: list[int]) -> str:
    return "-".join(str(i) for i in sorted(item_ids))


def build_recommendation(
    pieces: list[WardrobeItem],
    score: float,
    reason: str,
) -> OutfitRecommendation:
    key = outfit_key_for_ids([p.id for p in pieces[:3]])
    return OutfitRecommendation(
        outfit_key=key,
        score=round(min(1.0, max(0.0, score)), 3),
        reason=reason,
        pieces=[_piece_out(p) for p in pieces[:3]],
    )


def validate_outfit_ids(
    item_ids: list[int],
    by_id: dict[int, WardrobeItem],
) -> list[WardrobeItem] | None:
    if len(item_ids) != 3:
        return None
    pieces: list[WardrobeItem] = []
    for iid in item_ids:
        item = by_id.get(iid)
        if not item or item.in_laundry:
            return None
        pieces.append(item)
    if {p.slot for p in pieces} != {"top", "bottom", "shoes"}:
        return None
    slot_order = {"top": 0, "bottom": 1, "shoes": 2}
    pieces.sort(key=lambda p: slot_order.get(p.slot, 9))
    return pieces