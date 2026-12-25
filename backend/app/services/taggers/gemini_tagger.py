import json
import re

import httpx

from app.config import get_settings
from app.schemas import ItemTags
from app.services.taggers.base import ClothingTagger

PROMPT = """You label one clothing item in this photo. Reply with ONLY valid JSON:
{"type":"...","slot":"top|bottom|shoes|outerwear","color":"...","pattern":"solid|striped|checked|print",
 "formality":1-5,"warmth":1-5}"""


class GeminiTagger(ClothingTagger):
    async def tag_image(self, image_bytes: bytes, mime: str) -> ItemTags:
        settings = get_settings()
        if not settings.gemini_api_key:
            raise ValueError("GEMINI_API_KEY is not set")

        import base64

        b64 = base64.b64encode(image_bytes).decode("ascii")
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            "gemini-2.0-flash:generateContent"
        )
        body = {
            "contents": [
                {
                    "parts": [
                        {"text": PROMPT},
                        {"inline_data": {"mime_type": mime, "data": b64}},
                    ]
                }
            ]
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, params={"key": settings.gemini_api_key}, json=body)
            resp.raise_for_status()
            data = resp.json()

        text = data["candidates"][0]["content"]["parts"][0]["text"]
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if not match:
            raise ValueError(f"Gemini returned non-JSON: {text[:200]}")
        return ItemTags.model_validate(json.loads(match.group()))