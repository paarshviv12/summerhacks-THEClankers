import logging
from typing import Any, Dict, List

from app.ai.gemini_client import GeminiClient
from app.schemas.ai_schema import FLContext, NAIResult

logger = logging.getLogger(__name__)


class NAIAgent:
    def analyze(self, health_state: Dict[str, Any], recent_signals: List[Dict[str, Any]], context: Dict[str, Any]) -> dict:
        logger.info("NAIAgent.analyze called")
        fl_context = FLContext.model_validate(context)

        gemini = GeminiClient()
        if gemini.is_configured():
            prompt = (
                "Analyze the health state and recent signals. "
                "Return ONLY JSON with keys: insights (array), risk_updates (object), correlations (array), recommendations (array). "
                "Do not fabricate data; reference provided inputs. "
                f"Health state: {health_state}. Recent signals: {recent_signals}. Context: {fl_context.model_dump()}."
            )
            output = gemini.generate_json(prompt)
            validated = NAIResult.model_validate(output)
            logger.info("NAIAgent.analyze output", extra={"output": validated.model_dump()})
            return validated.model_dump()

        insights: List[str] = []
        recommendations: List[str] = []
        correlations: List[str] = []
        risk_updates: Dict[str, Any] = {}

        sleep_hours = fl_context.lifestyle.get("sleep_hours")
        if sleep_hours is not None and sleep_hours < 6:
            insights.append("Reported sleep below 6 hours.")
            recommendations.append("Increase sleep duration by 1-2 hours.")
            risk_updates["burnout"] = 0.3

        if "fatigue" in fl_context.symptoms and sleep_hours is not None:
            correlations.append("Low sleep correlated with fatigue.")

        if recent_signals:
            correlations.append(f"Recent signals reviewed: {len(recent_signals)}")

        result = NAIResult(
            insights=insights,
            risk_updates=risk_updates,
            correlations=correlations,
            recommendations=recommendations,
        )
        logger.info("NAIAgent.analyze output", extra={"output": result.model_dump()})
        return result.model_dump()
