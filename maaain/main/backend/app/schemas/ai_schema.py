from datetime import datetime
from typing import Any, Dict, List

from pydantic import BaseModel, Field


class FLContext(BaseModel):
    lifestyle: Dict[str, Any] = Field(default_factory=dict)
    symptoms: List[str] = Field(default_factory=list)
    habits: List[str] = Field(default_factory=list)
    risk_flags: List[str] = Field(default_factory=list)

    model_config = {"extra": "forbid"}


class NAIResult(BaseModel):
    insights: List[str] = Field(default_factory=list)
    risk_updates: Dict[str, Any] = Field(default_factory=dict)
    correlations: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)

    model_config = {"extra": "forbid"}


class MemorySummary(BaseModel):
    high_level: str
    signals: List[str] = Field(default_factory=list)
    risks: List[str] = Field(default_factory=list)
    updated_at: datetime

    model_config = {"extra": "forbid"}


class THAIOutput(BaseModel):
    response: str
    memory_summary: MemorySummary

    model_config = {"extra": "forbid"}


# ---------------------------------------------------------------------------
# Unified Output JSON — ActionService → /output endpoint → Frontend Tab 2
# ---------------------------------------------------------------------------

class RankedRisk(BaseModel):
    name: str
    score: float
    priority: int
    trend: str = "stable"
    confidence: float = 1.0
    drivers: List[str] = Field(default_factory=list)


class OutputJSON(BaseModel):
    ranked_risks: List[RankedRisk] = Field(default_factory=list)
    insights: List[str] = Field(default_factory=list)
    actions: List[str] = Field(default_factory=list)
    burnout_score: float = 0.0
    burnout_trend: str = "stable"
    confidence: float = 0.0
    status: str = "ok"
