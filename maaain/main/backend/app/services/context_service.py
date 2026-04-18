"""
Context Service — writes/reads context.md per user.

context.md is the shared state file for the FL questionnaire.
  - Tab 1 (FL agent questionnaire) WRITES to it
  - Tab 2 (Dashboard) reads AI report from it
  - Tab 3 (QnA) reads full context to answer questions

File location: storage/context_{user_id}.md
"""
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)


def _context_path(user_id: str) -> Path:
    base = Path(settings.reports_dir).parent  # storage/
    base.mkdir(parents=True, exist_ok=True)
    return base / f"context_{user_id}.md"


def write_context(user_id: str, questionnaire: dict, report_analysis: Optional[str] = None) -> str:
    """
    Write full context.md from completed questionnaire answers + optional report analysis.
    Returns the file path.
    """
    path = _context_path(user_id)
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")

    sections = [
        f"# Health Context — {user_id}",
        f"_Last updated: {now}_",
        "",
        "## Personal Profile",
        f"- **Age:** {questionnaire.get('age', 'Not provided')}",
        f"- **Gender:** {questionnaire.get('gender', 'Not provided')}",
        f"- **Height / Weight:** {questionnaire.get('height_weight', 'Not provided')}",
        f"- **Known conditions:** {questionnaire.get('known_conditions', 'None reported')}",
        "",
        "## Primary Concern",
        f"{questionnaire.get('primary_concern', 'Not specified')}",
        "",
        "## Sleep",
        f"- Hours per night: {questionnaire.get('sleep_hours', 'Unknown')}",
        f"- Sleep/wake time: {questionnaire.get('sleep_schedule', 'Unknown')}",
        f"- Feels refreshed: {questionnaire.get('feels_refreshed', 'Unknown')}",
        f"- Night wakeups: {questionnaire.get('night_wakeups', 'Unknown')}",
        f"- Screen use before bed: {questionnaire.get('screens_before_bed', 'Unknown')}",
        "",
        "## Energy & Fatigue",
        f"{questionnaire.get('energy_fatigue', 'Not described')}",
        "",
        "## Activity & Movement",
        f"- Daily steps / activity: {questionnaire.get('activity_level', 'Unknown')}",
        f"- Exercise routine: {questionnaire.get('exercise', 'None reported')}",
        f"- Prolonged sitting: {questionnaire.get('prolonged_sitting', 'Unknown')}",
        "",
        "## Nutrition Patterns",
        f"{questionnaire.get('nutrition', 'Not described')}",
        "",
        "## Mental State",
        f"- Stress level: {questionnaire.get('stress_level', 'Unknown')}",
        f"- Main stressors: {questionnaire.get('stressors', 'Not provided')}",
        f"- Anxiety / overwhelm: {questionnaire.get('anxiety', 'Unknown')}",
        "",
        "## Social & Behavioral",
        f"- Social connection: {questionnaire.get('social', 'Not described')}",
        f"- Screen time daily: {questionnaire.get('screen_time', 'Unknown')}",
        "",
        "## Medical & Family History",
        f"- Chronic conditions: {questionnaire.get('chronic_conditions', 'None')}",
        f"- Medications: {questionnaire.get('medications', 'None')}",
        f"- Family history: {questionnaire.get('family_history', 'Not provided')}",
        "",
        "## Lab Reports",
        f"{questionnaire.get('lab_context', 'No lab data provided')}",
        "",
        "## Routine Consistency",
        f"{questionnaire.get('consistency', 'Not described')}",
        "",
        "## Health Goals",
        f"{questionnaire.get('goals', 'Not specified')}",
    ]

    if report_analysis:
        sections += [
            "",
            "---",
            "## Lab Report Analysis (AI)",
            report_analysis,
        ]

    content = "\n".join(sections)
    path.write_text(content, encoding="utf-8")
    logger.info("context.md written", extra={"user_id": user_id, "path": str(path)})
    return str(path)


def append_report_analysis(user_id: str, analysis: str) -> None:
    """Append a lab report analysis section to existing context.md."""
    path = _context_path(user_id)
    existing = path.read_text(encoding="utf-8") if path.exists() else f"# Health Context — {user_id}\n"
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    addition = f"\n\n---\n## Lab Report Analysis — {now}\n\n{analysis}"
    path.write_text(existing + addition, encoding="utf-8")
    logger.info("Lab analysis appended to context.md", extra={"user_id": user_id})


def read_context(user_id: str) -> str:
    """Read context.md for a user. Returns empty string if not found."""
    path = _context_path(user_id)
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")
