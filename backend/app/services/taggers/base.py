from abc import ABC, abstractmethod

from app.config import get_settings
from app.schemas import ItemTags


class ClothingTagger(ABC):
    @abstractmethod
    async def tag_image(self, image_bytes: bytes, mime: str) -> ItemTags:
        raise NotImplementedError


def get_tagger() -> ClothingTagger:
    provider = get_settings().tagger_provider.lower()
    if provider == "ollama":
        from app.services.taggers.ollama_tagger import OllamaTagger

        return OllamaTagger()
    if provider == "gemini":
        from app.services.taggers.gemini_tagger import GeminiTagger

        return GeminiTagger()
    from app.services.taggers.mock_tagger import MockTagger

    return MockTagger()