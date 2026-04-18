"""
Chat route — FL context extraction + THAI answers only.

Pipeline:
  user message → FL (extract context) → THAI (answer using current state) → response

Rules:
  - No NAI calls here. NAI fires on ingest only.
  - No state mutations. Chat is strictly read-only.
  - FL output (FLContext) is passed to THAI as query context only.
"""
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.ai.fl_agent import FLAgent
from app.ai.thai_agent import THAIAgent
from app.core.database import get_db
from app.schemas.ai_schema import FLContext, THAIOutput
from app.schemas.health_schema import ChatRequest, ChatResponse
from app.services.state_service import HealthStateService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])
fl_agent = FLAgent()
thai_agent = THAIAgent()
state_service = HealthStateService()


@router.post("", response_model=ChatResponse)
def chat(payload: ChatRequest, db: Session = Depends(get_db)) -> ChatResponse:
    """
    FL extracts context from user message.
    THAI answers using current health state + extracted context.
    No state mutations occur here.
    """
    state = state_service.get_or_create(db, payload.user_id)
    state_dict = state_service.to_response(state).model_dump()

    try:
        # Step 1: FL — extract context from free-text message
        fl_output = fl_agent.extract(payload.message)
        fl_context = FLContext.model_validate(fl_output)

        # Step 2: THAI — answer user question using state + FL context
        # Enrich insights with any FL-derived risk flags for richer answers
        fl_hints: list[str] = []
        if fl_context.symptoms:
            fl_hints.append(f"User reports: {', '.join(fl_context.symptoms)}")
        if fl_context.risk_flags:
            fl_hints.append(f"Risk flags detected: {', '.join(fl_context.risk_flags)}")

        existing_insights = list(state.ai_insights or [])
        combined_insights = fl_hints + existing_insights

        thai_output = thai_agent.answer(
            state=state_dict,
            insights=combined_insights,
            question=payload.message,
        )
        thai_validated = THAIOutput.model_validate(thai_output)
        return ChatResponse(response=thai_validated.response)

    except Exception as exc:
        logger.exception(
            "Chat pipeline failed — using deterministic fallback",
            extra={"error": str(exc), "user_id": payload.user_id},
        )
        try:
            sleep_avg = (state_dict.get("habits", {}).get("sleep") or {}).get("rolling_avg_7d")
            burnout = (state_dict.get("risk_scores") or {}).get("burnout")
            lines: list[str] = []
            if sleep_avg and sleep_avg < 6.0:
                lines.append(f"Your 7-day average sleep is {sleep_avg:.1f}h — below the 6-hour threshold.")
                lines.append("Prioritise sleep recovery as the primary intervention.")
            if burnout and float(burnout) > 0.5:
                lines.append(f"Burnout score is elevated at {float(burnout):.0%}.")
            if not lines:
                lines.append("I'm tracking your health data. Log more signals for deeper analysis.")
            return ChatResponse(response=" ".join(lines))
        except Exception as nested:
            raise HTTPException(status_code=500, detail="Chat pipeline failed") from nested
