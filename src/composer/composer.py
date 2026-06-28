from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

from src.composer.composition_models import CompositionRequest, CompositionResult, CoverTemplate


class CoverComposer:
    def build_provider_payload(
        self,
        request: CompositionRequest,
        template: CoverTemplate,
        design_payload: dict[str, object],
    ) -> dict[str, Any]:
        return {
            "schema_version": "provider_payload_v1",
            "session_id": request.session_id,
            "phone_reference_images": [str(path) for path in request.phone_reference_paths],
            "analysis_file": str(request.analysis_path),
            "phone": request.analysis.get("phone", {}),
            "design": request.analysis.get("design", {}),
            "recommendations": request.analysis.get("recommendations", {}),
            "composition": design_payload,
            "instructions": {
                "goal": "Prepare a realistic phone cover composition for a future AI image provider.",
                "preserve_cover_design": True,
                "generate_image_now": False,
            },
        }

    def save_json(self, path: Path, payload: Any) -> None:
        path.write_text(json.dumps(self._json_safe(payload), indent=2), encoding="utf-8")

    def composition_payload(self, result: CompositionResult) -> dict[str, Any]:
        return {
            "schema_version": "composition_v1",
            "session_id": result.session_id,
            "composition_dir": result.composition_dir,
            "design_file": result.design_file,
            "normalized_design_file": result.normalized_design_file,
            "provider_payload_file": result.provider_payload_file,
            "template": result.template,
            "design_dimensions": result.design_dimensions,
            "ready_for_ai_provider": result.ready_for_ai_provider,
            "created_at": result.created_at,
            "metadata": result.metadata,
        }

    def _json_safe(self, value: Any) -> Any:
        if isinstance(value, Path):
            return str(value)
        if isinstance(value, datetime):
            return value.isoformat()
        if isinstance(value, Enum):
            return value.value
        if is_dataclass(value):
            return {key: self._json_safe(item) for key, item in asdict(value).items()}
        if isinstance(value, dict):
            return {self._json_safe(key): self._json_safe(item) for key, item in value.items()}
        if isinstance(value, (list, tuple)):
            return [self._json_safe(item) for item in value]
        return value
