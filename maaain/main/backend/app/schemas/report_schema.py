from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ExtractedBiomarker(BaseModel):
    name: str
    value: str
    unit: Optional[str] = None
    status: str = "normal"  # normal | high | low | critical


class ReportAnalysis(BaseModel):
    """Structured output from Gemini lab report analysis."""
    summary: str = ""
    biomarkers: List[ExtractedBiomarker] = Field(default_factory=list)
    conditions_flagged: List[str] = Field(default_factory=list)
    risk_signals: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    raw_text: str = ""


class QuestionnaireData(BaseModel):
    """Structured output from FL questionnaire completion."""
    age: Optional[str] = None
    gender: Optional[str] = None
    height_weight: Optional[str] = None
    known_conditions: Optional[str] = None
    primary_concern: Optional[str] = None
    sleep_hours: Optional[str] = None
    sleep_schedule: Optional[str] = None
    feels_refreshed: Optional[str] = None
    night_wakeups: Optional[str] = None
    screens_before_bed: Optional[str] = None
    energy_fatigue: Optional[str] = None
    activity_level: Optional[str] = None
    exercise: Optional[str] = None
    prolonged_sitting: Optional[str] = None
    nutrition: Optional[str] = None
    stress_level: Optional[str] = None
    stressors: Optional[str] = None
    anxiety: Optional[str] = None
    social: Optional[str] = None
    screen_time: Optional[str] = None
    chronic_conditions: Optional[str] = None
    medications: Optional[str] = None
    family_history: Optional[str] = None
    lab_context: Optional[str] = None
    consistency: Optional[str] = None
    goals: Optional[str] = None
