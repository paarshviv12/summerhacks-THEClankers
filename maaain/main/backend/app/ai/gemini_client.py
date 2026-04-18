"""
Gemini Client — uses google.genai SDK (not deprecated google.generativeai).

Supports:
  - generate_json(prompt)  → Dict
  - generate_text(prompt)  → str
  - analyze_file(file_bytes, mime_type, prompt) → str   (multimodal)
"""
import base64
import json
import logging
from typing import Any, Dict

from app.core.config import settings

logger = logging.getLogger(__name__)


class GeminiClient:
    def __init__(self, model_name: str = "gemini-2.0-flash") -> None:
        self.model_name = model_name
        self._client = None
        if settings.gemini_api_key:
            try:
                from google import genai
                self._client = genai.Client(api_key=settings.gemini_api_key)
                logger.info("Gemini client initialised", extra={"model": model_name})
            except Exception as exc:
                logger.warning("Gemini client unavailable", extra={"error": str(exc)})

    def is_configured(self) -> bool:
        return self._client is not None

    def generate_json(self, prompt: str) -> Dict[str, Any]:
        if not self._client:
            raise RuntimeError("Gemini not configured")
        response = self._client.models.generate_content(
            model=self.model_name,
            contents=prompt,
        )
        text = response.text or ""
        return self._parse_json(text)

    def generate_text(self, prompt: str) -> str:
        if not self._client:
            raise RuntimeError("Gemini not configured")
        response = self._client.models.generate_content(
            model=self.model_name,
            contents=prompt,
        )
        return (response.text or "").strip()

    def analyze_file(self, file_bytes: bytes, mime_type: str, prompt: str) -> str:
        """
        Multimodal: send file bytes + prompt to Gemini.
        Used for lab report analysis (PDF / image).
        Returns raw text response.
        """
        if not self._client:
            raise RuntimeError("Gemini not configured")
        from google.genai import types
        part_file = types.Part.from_bytes(data=file_bytes, mime_type=mime_type)
        part_text = types.Part.from_text(text=prompt)
        response = self._client.models.generate_content(
            model=self.model_name,
            contents=[types.Content(parts=[part_file, part_text])],
        )
        return (response.text or "").strip()

    def _parse_json(self, text: str) -> Dict[str, Any]:
        # Strip markdown code fences if present
        clean = text.strip()
        if clean.startswith("```"):
            lines = clean.split("\n")
            clean = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
        try:
            return json.loads(clean)
        except json.JSONDecodeError:
            start = clean.find("{")
            end = clean.rfind("}")
            if start != -1 and end != -1 and end > start:
                try:
                    return json.loads(clean[start: end + 1])
                except json.JSONDecodeError:
                    pass
        raise ValueError(f"Gemini output is not valid JSON. Raw: {text[:300]}")
