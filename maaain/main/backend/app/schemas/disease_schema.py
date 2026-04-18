from typing import Any, Dict, List

from pydantic import BaseModel, Field


class DiseaseRisk(BaseModel):
    risk_score: float = Field(..., ge=0.0, le=1.0, description="0.0 = no risk, 1.0 = maximum modelled risk")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Data quality factor")
    trend: str = Field(..., description="increasing | decreasing | volatile | stable | insufficient_data")
    drivers: List[str] = Field(default_factory=list, description="State fields that drove this score")


class DiseaseRisksResponse(BaseModel):
    diseases: Dict[str, DiseaseRisk]

    model_config = {"extra": "forbid"}


class RiskSummary(BaseModel):
    """Flat /risks endpoint response shape."""
    status: str
    burnout_score: float = Field(0.0, ge=0.0, le=1.0)
    trend: str = "stable"
    confidence: float = Field(0.0, ge=0.0, le=1.0)
    contributors: List[str] = Field(default_factory=list)
    disease_risks: Dict[str, Any] = Field(default_factory=dict)
    correlations: List[str] = Field(default_factory=list)
    insights: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
