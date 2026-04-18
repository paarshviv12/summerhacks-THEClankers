from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field, model_validator


class SignalCreate(BaseModel):
    user_id: str
    timestamp: Optional[datetime] = None
    type: str = Field(..., examples=["sleep", "lab", "activity", "mood"])
    value_numeric: Optional[float] = None
    value_text: Optional[str] = None
    unit: str
    source: str = Field(..., examples=["user", "wearable", "lab"])
    confidence: float = Field(..., ge=0.0, le=1.0)

    @model_validator(mode="after")
    def validate_value_exclusive(self) -> "SignalCreate":
        has_numeric = self.value_numeric is not None
        has_text = self.value_text is not None
        if has_numeric == has_text:
            raise ValueError("Provide exactly one of value_numeric or value_text")
        return self


class HealthStateResponse(BaseModel):
    user_id: str
    state_version: int
    biomarkers: Dict[str, Any]
    habits: Dict[str, Any]
    mental_state: Dict[str, Any]
    risk_scores: Dict[str, Any]
    conditions: Dict[str, Any]
    deviation_metrics: Dict[str, Any]
    ai_insights: list[str]
    ai_recommendations: list[str]
    ai_correlations: list[str]
    memory_summary: Dict[str, Any]
    last_updated: Optional[datetime]


class IngestLogRequest(BaseModel):
    user_id: str
    timestamp: Optional[datetime] = None
    type: str = Field(..., examples=["sleep", "activity", "mood"])
    value_numeric: Optional[float] = None
    value_text: Optional[str] = None
    unit: str
    source: str = "user"
    confidence: float = Field(0.9, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def validate_value_exclusive(self) -> "IngestLogRequest":
        has_numeric = self.value_numeric is not None
        has_text = self.value_text is not None
        if has_numeric == has_text:
            raise ValueError("Provide exactly one of value_numeric or value_text")
        return self


class IngestReportRequest(BaseModel):
    user_id: str
    timestamp: Optional[datetime] = None
    report_type: str
    file_name: str
    content_base64: str
    source: str = "lab"
    confidence: float = Field(0.8, ge=0.0, le=1.0)


class IngestResponse(BaseModel):
    signal_id: int
    signal_ids: Optional[list[int]] = None
    stored_report_path: Optional[str] = None


class InsightResponse(BaseModel):
    insights: Dict[str, Any]


class RiskResponse(BaseModel):
    risks: Dict[str, Any]


class ChatRequest(BaseModel):
    user_id: str
    message: str


class ChatResponse(BaseModel):
    response: str
