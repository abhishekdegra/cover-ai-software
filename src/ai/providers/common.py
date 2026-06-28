from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, TYPE_CHECKING, TypeVar
from uuid import uuid4

from src.ai.provider import AiProviderConfig, AiProviderError

if TYPE_CHECKING:
    from src.mvp.models import AnalysisResult, GenerationRequest, PreviewResult

T = TypeVar("T")


class ProviderSafetyMixin:
    config: AiProviderConfig

    def _retry(self, action: Callable[[], T], operation_name: str) -> T:
        last_error: Exception | None = None
        attempts = max(1, self.config.max_retries + 1)
        for attempt in range(1, attempts + 1):
            try:
                return action()
            except Exception as exc:
                last_error = exc
                if attempt == attempts:
                    break
                time.sleep(min(2**attempt, 5))
        raise AiProviderError(f"{operation_name} failed after {attempts} attempts: {last_error}") from last_error

    def _not_configured_analysis(self, request: "GenerationRequest") -> "AnalysisResult":
        from src.mvp.models import AnalysisResult

        analysis = {
            "status": "not_configured",
            "provider": self.config.provider_name,
            "message": f"{self.config.provider_name} provider is not configured. Missing API key.",
            "phone": {
                "brand": "",
                "model": "",
                "color": "",
                "camera_layout": "",
                "camera_position": "",
                "estimated_case_type": "",
            },
            "design": {
                "orientation": "",
                "dominant_colors": [],
                "transparent_background": request.cover_design.has_alpha,
            },
            "recommendations": {
                "best_camera_cutout": "",
                "placement_notes": "Configure an API key to enable real phone understanding.",
                "rendering_notes": "Not Configured result; no external AI call was made.",
            },
        }
        analysis_path = request.session_working_dir / f"{self.config.provider_name}_not_configured_analysis.json"
        analysis_path.write_text(json.dumps(analysis, indent=2), encoding="utf-8")
        return AnalysisResult(
            provider=self.config.provider_name,
            model=self.config.preview_model,
            reference_count=len(request.phone_reference_paths),
            analysis=analysis,
            analysis_path=analysis_path,
            summary=f"{self.config.provider_name} provider not configured.",
            confidence=0.0,
            created_at=datetime.now(timezone.utc),
            metadata={"status": "not_configured", "api_call_made": False},
        )

    def _not_configured_preview(self, request: "GenerationRequest") -> "PreviewResult":
        from src.mvp.models import PreviewResult

        return PreviewResult(
            preview_id=str(uuid4()),
            image_path=request.cover_design.normalized_path,
            provider=self.config.provider_name,
            model=self.config.preview_model,
            prompt=request.prompt,
            status="not_configured",
            request_id=None,
            created_at=datetime.now(timezone.utc),
            metadata={"status": "not_configured", "api_call_made": False},
        )

    def _json_from_text(self, text: str, provider_name: str) -> dict[str, Any]:
        cleaned = text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            if cleaned.lower().startswith("json"):
                cleaned = cleaned[4:]
        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise AiProviderError(f"{provider_name} returned invalid JSON: {exc}") from exc
        if not isinstance(parsed, dict):
            raise AiProviderError(f"{provider_name} JSON response must be an object.")
        return parsed

    def _save_json(self, path: Path, payload: dict[str, Any]) -> Path:
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return path
