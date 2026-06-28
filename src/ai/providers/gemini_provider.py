from __future__ import annotations

import json
import mimetypes
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.ai.provider import AiProviderConfig, AiProviderError
from src.ai.providers.common import ProviderSafetyMixin
from src.ai.providers.mock_provider import MockProvider
from src.mvp.models import AnalysisResult, GenerationRequest, MarketplaceImage, PreviewResult


class GeminiProvider(ProviderSafetyMixin):
    REQUIRED_TOP_LEVEL_KEYS = {"phone", "design", "recommendations"}
    PHONE_KEYS = {"brand", "model", "color", "camera_layout", "camera_position", "estimated_case_type"}
    DESIGN_KEYS = {"orientation", "dominant_colors", "transparent_background"}
    RECOMMENDATION_KEYS = {"best_camera_cutout", "placement_notes", "rendering_notes"}

    RESPONSE_SCHEMA: dict[str, Any] = {
        "type": "object",
        "properties": {
            "phone": {
                "type": "object",
                "properties": {
                    "brand": {"type": "string"},
                    "model": {"type": "string"},
                    "color": {"type": "string"},
                    "camera_layout": {"type": "string"},
                    "camera_position": {"type": "string"},
                    "estimated_case_type": {"type": "string"},
                },
                "required": sorted(PHONE_KEYS),
            },
            "design": {
                "type": "object",
                "properties": {
                    "orientation": {"type": "string"},
                    "dominant_colors": {"type": "array", "items": {"type": "string"}},
                    "transparent_background": {"type": "boolean"},
                },
                "required": sorted(DESIGN_KEYS),
            },
            "recommendations": {
                "type": "object",
                "properties": {
                    "best_camera_cutout": {"type": "string"},
                    "placement_notes": {"type": "string"},
                    "rendering_notes": {"type": "string"},
                },
                "required": sorted(RECOMMENDATION_KEYS),
            },
        },
        "required": sorted(REQUIRED_TOP_LEVEL_KEYS),
    }

    def __init__(self, config: AiProviderConfig | None = None) -> None:
        self.config = config or AiProviderConfig.from_settings("gemini")
        self.validate_configuration()

    def validate_configuration(self) -> None:
        self.config.validate(require_api_key=False)

    def analyze_phone_references(self, request: GenerationRequest) -> AnalysisResult:
        if not self.config.api_key:
            return self._not_configured_analysis(request)

        self._validate_request(request)
        try:
            raw_analysis = self._retry(lambda: self._call_gemini(request), "Gemini phone analysis")
            analysis = self._parse_json_response(raw_analysis)
            self._validate_analysis_json(analysis)
            analysis_path = self._save_analysis(request.session_working_dir, analysis)
        except AiProviderError:
            raise
        except Exception as exc:
            raise AiProviderError(f"Gemini phone analysis failed: {exc}") from exc

        return AnalysisResult(
            provider=self.config.provider_name,
            model=self.config.preview_model,
            reference_count=len(request.phone_reference_paths),
            analysis=analysis,
            analysis_path=analysis_path,
            summary=self._summary_from_analysis(analysis),
            confidence=1.0,
            created_at=datetime.now(timezone.utc),
            metadata={"analysis_file": str(analysis_path)},
        )

    def generate_preview(self, request: GenerationRequest) -> PreviewResult:
        if not self.config.api_key:
            return self._not_configured_preview(request)
        preview = MockProvider().generate_preview(request)
        return PreviewResult(
            preview_id=preview.preview_id,
            image_path=preview.image_path,
            provider=self.config.provider_name,
            model=self.config.preview_model,
            prompt=preview.prompt,
            status="placeholder",
            request_id=preview.request_id,
            created_at=preview.created_at,
            metadata={"real_image_generation": False, "placeholder_provider": "mock"},
        )

    def generate_marketplace_batch(self, request: GenerationRequest) -> list[MarketplaceImage]:
        if not self.config.api_key:
            return []
        return []

    def _validate_request(self, request: GenerationRequest) -> None:
        if not 3 <= len(request.phone_reference_paths) <= 5:
            raise AiProviderError("Gemini analysis requires 3 to 5 phone reference images.")
        missing = [path for path in request.phone_reference_paths if not path.exists()]
        if missing:
            raise AiProviderError(f"Phone reference images are missing: {missing}")
        if not request.cover_design.normalized_path.exists():
            raise AiProviderError("Cover design image is missing.")

    def _call_gemini(self, request: GenerationRequest) -> str:
        try:
            from google import genai
            from google.genai import types
        except ImportError as exc:
            raise AiProviderError(
                "google-genai is not installed. Install requirements before using GeminiProvider."
            ) from exc

        client = genai.Client(api_key=self.config.api_key)
        contents: list[Any] = [self._analysis_prompt()]
        for image_path in request.phone_reference_paths:
            contents.append(
                types.Part.from_bytes(
                    data=image_path.read_bytes(),
                    mime_type=self._mime_type(image_path),
                )
            )
        contents.append("Cover design image:")
        contents.append(
            types.Part.from_bytes(
                data=request.cover_design.normalized_path.read_bytes(),
                mime_type=self._mime_type(request.cover_design.normalized_path),
            )
        )

        response = client.models.generate_content(
            model=self.config.preview_model,
            contents=contents,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=self.RESPONSE_SCHEMA,
            ),
        )
        if not response.text:
            raise AiProviderError("Gemini returned an empty analysis response.")
        return response.text

    def _analysis_prompt(self) -> str:
        return (
            "Analyze the uploaded phone reference images and cover design image. "
            "Return ONLY valid JSON. Do not include markdown, commentary, or extra keys. "
            "Use empty strings for unknown phone details. The JSON must match exactly this shape: "
            "{"
            '"phone":{"brand":"","model":"","color":"","camera_layout":"","camera_position":"","estimated_case_type":""},'
            '"design":{"orientation":"","dominant_colors":[],"transparent_background":false},'
            '"recommendations":{"best_camera_cutout":"","placement_notes":"","rendering_notes":""}'
            "}."
        )

    def _parse_json_response(self, raw_text: str) -> dict[str, Any]:
        text = raw_text.strip()
        if text.startswith("```"):
            text = text.strip("`")
            if text.startswith("json"):
                text = text[4:]
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError as exc:
            raise AiProviderError(f"Gemini returned invalid JSON: {exc}") from exc
        if not isinstance(parsed, dict):
            raise AiProviderError("Gemini JSON response must be an object.")
        return parsed

    def _validate_analysis_json(self, analysis: dict[str, Any]) -> None:
        if set(analysis) != self.REQUIRED_TOP_LEVEL_KEYS:
            raise AiProviderError("Gemini JSON response has invalid top-level keys.")
        self._validate_section(analysis["phone"], self.PHONE_KEYS, "phone")
        self._validate_section(analysis["design"], self.DESIGN_KEYS, "design")
        self._validate_section(analysis["recommendations"], self.RECOMMENDATION_KEYS, "recommendations")

        if not isinstance(analysis["design"]["dominant_colors"], list):
            raise AiProviderError("design.dominant_colors must be a list.")
        if not isinstance(analysis["design"]["transparent_background"], bool):
            raise AiProviderError("design.transparent_background must be a boolean.")

    def _validate_section(self, section: Any, required_keys: set[str], section_name: str) -> None:
        if not isinstance(section, dict):
            raise AiProviderError(f"{section_name} must be an object.")
        if set(section) != required_keys:
            raise AiProviderError(f"{section_name} has invalid keys.")
        for key, value in section.items():
            if key == "dominant_colors":
                continue
            if key == "transparent_background":
                continue
            if not isinstance(value, str):
                raise AiProviderError(f"{section_name}.{key} must be a string.")

    def _save_analysis(self, session_working_dir: Path, analysis: dict[str, Any]) -> Path:
        analysis_path = session_working_dir / "analysis.json"
        analysis_path.write_text(json.dumps(analysis, indent=2), encoding="utf-8")
        return analysis_path

    def _mime_type(self, image_path: Path) -> str:
        return mimetypes.guess_type(image_path.name)[0] or "image/png"

    def _summary_from_analysis(self, analysis: dict[str, Any]) -> str:
        phone = analysis["phone"]
        brand_model = " ".join(part for part in [phone["brand"], phone["model"]] if part).strip()
        return brand_model or "Gemini phone analysis completed."
