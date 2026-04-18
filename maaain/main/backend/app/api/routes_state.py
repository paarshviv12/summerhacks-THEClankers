from typing import Any, Dict

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.health_schema import HealthStateResponse
from app.services.action_service import ActionService
from app.services.state_service import HealthStateService

router = APIRouter(tags=["state"])
state_service = HealthStateService()
action_service = ActionService()


@router.get("/state", response_model=HealthStateResponse)
def get_state(user_id: str, db: Session = Depends(get_db)) -> HealthStateResponse:
    state = state_service.get_or_create(db, user_id)
    return state_service.to_response(state)


@router.get("/insights", response_model=Dict[str, Any])
def get_insights(user_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    state = state_service.get_or_create(db, user_id)
    return action_service.get_insights(state)


@router.get("/risks", response_model=Dict[str, Any])
def get_risks(user_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    state = state_service.get_or_create(db, user_id)
    return action_service.get_risks(state)
