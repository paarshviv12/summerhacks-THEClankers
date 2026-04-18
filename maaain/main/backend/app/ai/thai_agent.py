import logging
from datetime import datetime
from typing import Any, Dict, List

from app.ai.gemini_client import GeminiClient
from app.schemas.ai_schema import MemorySummary, THAIOutput

logger = logging.getLogger(__name__)


class THAIAgent:
    def answer(self, state: Dict[str, Any], insights: List[str], question: str) -> dict:
        logger.info("THAIAgent.answer called")
        gemini = GeminiClient()
        if gemini.is_configured():
            prompt = (
                "Generate a brief response to the user question using the provided insights. "
                "Return ONLY JSON with keys: response (string), memory_summary (object). "
                "memory_summary must include: high_level (string), signals (array), risks (array), updated_at (ISO datetime). "
                f"Question: {question}. Insights: {insights}. State: {state}."
            )
            output = gemini.generate_json(prompt)
            validated = THAIOutput.model_validate(output)
            logger.info("THAIAgent.answer output", extra={"output": validated.model_dump()})
            return validated.model_dump()

        summary_points = insights[:2]
        response = " ".join(summary_points) if summary_points else "Thanks for sharing. I'm tracking this."

        memory = MemorySummary(
            high_level=question[:120],
            signals=["chat"],
            risks=["burnout"] if "burnout" in (state.get("risk_scores") or {}) else [],
            updated_at=datetime.utcnow(),
        )

        output = THAIOutput(response=response, memory_summary=memory)
        logger.info("THAIAgent.answer output", extra={"output": output.model_dump()})
        return output.model_dump()
