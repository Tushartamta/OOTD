import base64
import json
import re

import httpx

from app.config import get_settings
from app.schemas import ItemTags
from app.services.taggers.base import ClothingTagger

PROMPT = """You label one clothing item in this photo. Reply with ONLY valid JSON, no markdown:
{"type":"...","slot":"top|bottom|shoes|outerwear","color":"...","pattern":"solid|striped|checked|print",
 "formality":1-5,"warmth":1-5}
formality 1=very casual, 5=formal. warmth 1=summer, 5=heavy winter."""


class OllamaTagger(ClothingTagger):
    async def tag_image(self, image_bytes: bytes, mime: str) -> ItemTags:
        settings = get_settings()
        b64 = base64.b64encode(image_bytes).decode("ascii")
        payload = {
            "model": settings.ollama_vision_model,
            "prompt": PROMPT,
            "stream": False,
            "images": [b64],
        }
        url = f"{settings.ollama_base_url.rstrip('/')}/api/generate"
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            text = resp.json().get("response", "")

        match = re.search(r"\{.*\}", text, re.DOTALL)
        if not match:
            raise ValueError(f"Ollama returned non-JSON: {text[:200]}")
        data = json.loads(match.group())
        return ItemTags.model_validate(data)