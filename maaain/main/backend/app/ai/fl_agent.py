import logging
import re
from typing import Dict, List

from app.ai.gemini_client import GeminiClient
from app.schemas.ai_schema import FLContext

logger = logging.getLogger(__name__)


class FLAgent:
    def extract(self, text: str) -> dict:
        logger.info("FLAgent.extract called")
        gemini = GeminiClient()
        if gemini.is_configured():
            prompt = (
                "Extract structured context from the user input. "
                "Return ONLY JSON with keys: lifestyle (object), symptoms (array), habits (array), risk_flags (array). "
                f"Input: {text}"
            )
            output = gemini.generate_json(prompt)
            validated = FLContext.model_validate(output)
            logger.info("FLAgent.extract output", extra={"output": validated.model_dump()})
            return validated.model_dump()

        lifestyle: Dict[str, float] = {}
        symptoms: List[str] = []
        habits: List[str] = []
        risk_flags: List[str] = []

        sleep_match = re.search(r"(\d+(?:\.\d+)?)\s*hours?\b", text.lower())
        if sleep_match:
            sleep_hours = float(sleep_match.group(1))
            lifestyle["sleep_hours"] = sleep_hours
            habits.append("sleep")
            if sleep_hours < 6:
                risk_flags.append("low_sleep")

        if any(word in text.lower() for word in ["exhausted", "tired", "fatigued"]):
            symptoms.append("fatigue")
            if "low_sleep" not in risk_flags:
                risk_flags.append("fatigue")

        context = FLContext(
            lifestyle=lifestyle,
            symptoms=symptoms,
            habits=habits,
            risk_flags=risk_flags,
        )
        logger.info("FLAgent.extract output", extra={"output": context.model_dump()})
        return context.model_dump()
