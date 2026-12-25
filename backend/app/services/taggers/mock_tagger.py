import hashlib
import random

from app.schemas import ItemTags
from app.services.taggers.base import ClothingTagger

SLOTS = ["top", "bottom", "shoes", "outerwear"]
TYPES = {
    "top": ["t-shirt", "shirt", "hoodie", "sweater", "blouse"],
    "bottom": ["jeans", "chinos", "trousers", "shorts", "skirt"],
    "shoes": ["sneakers", "loafers", "boots", "sandals"],
    "outerwear": ["jacket", "coat", "blazer"],
}
COLORS = ["navy", "black", "white", "beige", "brown", "grey", "denim", "green", "red"]
PATTERNS = ["solid", "striped", "checked", "print"]


class MockTagger(ClothingTagger):
    """Deterministic fake tags for dev without Ollama/Gemini."""

    async def tag_image(self, image_bytes: bytes, mime: str) -> ItemTags:
        seed = int(hashlib.sha256(image_bytes).hexdigest()[:8], 16)
        rng = random.Random(seed)
        slot = rng.choice(SLOTS)
        return ItemTags(
            type=rng.choice(TYPES[slot]),
            slot=slot,  # type: ignore[arg-type]
            color=rng.choice(COLORS),
            pattern=rng.choice(PATTERNS),
            formality=rng.randint(1, 5),
            warmth=rng.randint(1, 5),
        )