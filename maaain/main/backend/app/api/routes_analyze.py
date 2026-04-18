"""
POST /analyze/report — Gemini multimodal lab report analysis.

Accepts: file bytes (PDF, image, text) + user_id
Returns: ReportAnalysis (biomarkers, conditions, risk signals, recommendations)
Also: appends analysis to context.md for QnA access

POST /context — Write or update questionnaire data to context.md
GET  /context — Read context.md for a user
"""
import logging
import mimetypes

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.ai.gemini_client import GeminiClient
from app.core.database import get_db
from app.schemas.report_schema import QuestionnaireData, ReportAnalysis
from app.services.context_service import append_report_analysis, read_context, write_context

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/analyze", tags=["analyze"])

_REPORT_ANALYSIS_PROMPT = """
You are a medical data extraction assistant for a health monitoring app.
Analyze this health/lab report and extract structured information.

IMPORTANT: You are a health assistant, not a stress counselor. Focus purely on physical health metrics.
Do NOT analyze or mention stress, anxiety, mental health, or emotional wellbeing.

Return ONLY valid JSON (no markdown fences) in this exact format:
{
  "summary": "2-3 sentence plain English summary of the key health findings",
  "biomarkers": [
    {"name": "Glucose", "value": "110", "unit": "mg/dL", "status": "high"}
  ],
  "conditions_flagged": ["pre-diabetes", "low iron"],
  "risk_signals": ["elevated glucose may indicate metabolic risk", "low Vitamin D"],
  "recommendations": ["Follow up with doctor about glucose levels", "Increase Vitamin D intake"],
  "raw_text": "brief summary of what the document contains"
}

Status for biomarkers must be one of: normal, high, low, critical

If the file is not a health/lab report, return:
{"summary": "This does not appear to be a health report.", "biomarkers": [], "conditions_flagged": [], "risk_signals": [], "recommendations": [], "raw_text": ""}
"""

_QUESTIONNAIRE_ANALYSIS_PROMPT = """
You are a health analysis AI. Based on the user's questionnaire responses below,
generate a HEALTH ONLY analysis (no stress counseling, no mental health advice — physical health only).

Questionnaire data:
{questionnaire_json}

Return ONLY valid JSON:
{{
  "summary": "2-3 sentence health summary based on responses",
  "risk_signals": ["list of physical health risk signals identified"],
  "recommendations": ["list of actionable physical health recommendations"],
  "biomarkers_to_watch": ["glucose", "blood pressure", "etc based on their profile"]
}}
"""


@router.post("/report", response_model=ReportAnalysis)
async def analyze_report(
    user_id: str = Form(...),
    file: UploadFile = File(...),
) -> ReportAnalysis:
    """
    Analyze a health/lab report using Gemini multimodal.
    Saves analysis to context.md.
    """
    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Empty file")

    filename = file.filename or "report"
    mime_type = file.content_type or _guess_mime(filename)

    gemini = GeminiClient()
    if gemini.is_configured():
        try:
            raw = gemini.analyze_file(file_bytes, mime_type, _REPORT_ANALYSIS_PROMPT)
            parsed = gemini._parse_json(raw)
            analysis = ReportAnalysis(
                summary=parsed.get("summary", ""),
                biomarkers=[],
                conditions_flagged=parsed.get("conditions_flagged", []),
                risk_signals=parsed.get("risk_signals", []),
                recommendations=parsed.get("recommendations", []),
                raw_text=parsed.get("raw_text", ""),
            )
            # Parse biomarkers
            for b in parsed.get("biomarkers", []):
                from app.schemas.report_schema import ExtractedBiomarker
                try:
                    analysis.biomarkers.append(ExtractedBiomarker(**b))
                except Exception:
                    pass

            # Append to context.md
            context_text = _format_analysis_for_context(analysis, filename)
            append_report_analysis(user_id, context_text)
            logger.info("Report analyzed", extra={"user_id": user_id, "file": filename})
            return analysis
        except Exception as exc:
            logger.warning("Gemini report analysis failed", extra={"error": str(exc)})
            # Fall through to fallback

    # Deterministic fallback
    fallback = ReportAnalysis(
        summary=f"Report '{filename}' received. AI analysis unavailable — Gemini quota exceeded or not configured.",
        risk_signals=["Manual review required"],
        recommendations=["Please check your Gemini API quota and try again"],
        raw_text=f"File: {filename}, size: {len(file_bytes)} bytes",
    )
    append_report_analysis(user_id, f"Report uploaded: {filename} (AI analysis unavailable)")
    return fallback


@router.post("/questionnaire")
def save_questionnaire(
    user_id: str,
    data: QuestionnaireData,
    db: Session = Depends(get_db),
) -> dict:
    """Save completed questionnaire to context.md."""
    path = write_context(user_id, data.model_dump(exclude_none=True))
    logger.info("Questionnaire saved", extra={"user_id": user_id})
    return {"status": "saved", "path": path}


@router.get("/context")
def get_context(user_id: str) -> dict:
    """Read context.md for a user."""
    content = read_context(user_id)
    return {"user_id": user_id, "context": content, "has_context": bool(content.strip())}


def _guess_mime(filename: str) -> str:
    mime, _ = mimetypes.guess_type(filename)
    return mime or "application/octet-stream"


def _format_analysis_for_context(analysis: ReportAnalysis, filename: str) -> str:
    lines = [f"**File:** {filename}", f"**Summary:** {analysis.summary}"]
    if analysis.biomarkers:
        lines.append("\n**Biomarkers:**")
        for b in analysis.biomarkers:
            lines.append(f"- {b.name}: {b.value} {b.unit or ''} ({b.status})")
    if analysis.conditions_flagged:
        lines.append(f"\n**Conditions flagged:** {', '.join(analysis.conditions_flagged)}")
    if analysis.risk_signals:
        lines.append("\n**Risk signals:**")
        for r in analysis.risk_signals:
            lines.append(f"- {r}")
    if analysis.recommendations:
        lines.append("\n**Recommendations:**")
        for r in analysis.recommendations:
            lines.append(f"- {r}")
    return "\n".join(lines)
