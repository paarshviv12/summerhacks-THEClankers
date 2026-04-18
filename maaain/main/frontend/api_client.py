import base64
import os
from typing import Any, Dict, Optional

import requests


class APIClient:
    def __init__(self, base_url: Optional[str] = None, timeout: int = 10) -> None:
        self.base_url = base_url or os.getenv("BACKEND_URL", "http://localhost:8000")
        self.timeout = timeout

    # ------------------------------------------------------------------
    # Core pipeline endpoints
    # ------------------------------------------------------------------

    def get_output(self, user_id: str) -> Dict[str, Any]:
        """Canonical unified output: ranked_risks + insights + actions."""
        return self._get("/output", params={"user_id": user_id})

    def analyze_report(self, user_id: str, file_bytes: bytes, filename: str, content_type: str) -> Dict[str, Any]:
        """Upload a health report for Gemini analysis. Returns ReportAnalysis."""
        import io
        files = {"file": (filename, io.BytesIO(file_bytes), content_type)}
        data = {"user_id": user_id}
        response = requests.post(
            self.base_url + "/analyze/report",
            files=files,
            data=data,
            timeout=60,  # longer timeout for file analysis
        )
        response.raise_for_status()
        return response.json()

    def save_questionnaire(self, user_id: str, questionnaire: Dict[str, Any]) -> Dict[str, Any]:
        """Save completed FL questionnaire to context.md."""
        return self._post(f"/analyze/questionnaire?user_id={user_id}", json=questionnaire)

    def get_context(self, user_id: str) -> Dict[str, Any]:
        """Read context.md for a user."""
        return self._get("/analyze/context", params={"user_id": user_id})

    def ingest_log(self, data: Dict[str, Any]) -> Dict[str, Any]:
        return self._post("/ingest/log", json=data)

    def ingest_report(self, data: Dict[str, Any]) -> Dict[str, Any]:
        return self._post("/ingest/report", json=data)

    def chat(self, user_id: str, message: str) -> Dict[str, Any]:
        return self._post("/chat", json={"user_id": user_id, "message": message})

    # ------------------------------------------------------------------
    # System / debug endpoints
    # ------------------------------------------------------------------

    def get_health(self) -> Dict[str, Any]:
        return self._get("/health")

    def get_state(self, user_id: str) -> Dict[str, Any]:
        return self._get("/state", params={"user_id": user_id})

    def get_risks(self, user_id: str) -> Dict[str, Any]:
        return self._get("/risks", params={"user_id": user_id})

    def get_insights(self, user_id: str) -> Dict[str, Any]:
        return self._get("/insights", params={"user_id": user_id})

    def get_system_status(self) -> Dict[str, Any]:
        return self._get("/system/status")

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def encode_file(file_bytes: bytes) -> str:
        return base64.b64encode(file_bytes).decode("utf-8")

    def _get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        response = requests.get(self.base_url + path, params=params, timeout=self.timeout)
        response.raise_for_status()
        return response.json()

    def _post(self, path: str, json: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        response = requests.post(self.base_url + path, json=json, timeout=self.timeout)
        response.raise_for_status()
        return response.json()
