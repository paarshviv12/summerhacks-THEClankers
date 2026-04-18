"""
GET /output — Canonical unified output endpoint.

Returns OutputJSON: ranked_risks + insights + actions in a single call.
This is the sole data source for frontend Tab 2 (Health Dashboard).
No state mutations. Read-only.
"""
import logging

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.ai_schema import OutputJSON
from app.services.action_service import ActionService
from app.services.state_service import HealthStateService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["output"])

_state_service = HealthStateService()
_action_service = ActionService()


@router.get("/output", response_model=OutputJSON)
def get_output(user_id: str, db: Session = Depends(get_db)) -> OutputJSON:
    """
    Return the unified health output for a user:
      - ranked_risks: sorted list of all active risks with score + priority
      - insights: top causal insight messages
      - actions: top recommended action strings
      - burnout_score / burnout_trend: top-level burnout summary
      - confidence: data quality score (0–1)
    """
    state = _state_service.get_or_create(db, user_id)
    output = _action_service.get_output(state)
    logger.info(
        "Output endpoint served",
        extra={"user_id": user_id, "status": output.status, "risks": len(output.ranked_risks)},
    )
    return output
