from __future__ import annotations

import base64
import json
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any

from src.ai.provider import AiProviderConfig, AiProviderError
from src.ai.providers.common import ProviderSafetyMixin
from src.ai.providers.mock_provider import MockProvider
from src.mvp.models import AnalysisResult, GenerationRequest, MarketplaceImage, PreviewResult


class OpenAiProvider(ProviderSafetyMixin):
    ANALYSIS_ENDPOINT = "https://api.openai.com/v1/responses"

    def __init__(self, config: AiProviderConfig | None = None) -> None:
        self.config = config or AiProviderConfig.from_settings("openai")
        self.validate_configuration()

    def validate_configuration(self) -> None:
        self.config.validate(require_api_key=False)

    def analyze_phone_references(self, request: GenerationRequest) -> AnalysisResult:
        if not self.config.api_key:
            return self._not_configured_analysis(request)
        self._validate_request(request)
        raw_response = self._retry(lambda: self._call_openai_analysis(request), "OpenAI phone analysis")
        analysis = self._parse_analysis_response(raw_response)
        analysis_path = request.session_working_dir / "analysis.json"
        self._save_json(analysis_path, analysis)
        return AnalysisResult(
            provider=self.config.provider_name,
            model=self.config.preview_model,
            reference_count=len(request.phone_reference_paths),
            analysis=analysis,
            analysis_path=analysis_path,
            summary="OpenAI phone analysis completed.",
            confidence=1.0,
            created_at=datetime.now(timezone.utc),
            metadata={"analysis_file": str(analysis_path), "api_call_made": True},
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
            raise AiProviderError("OpenAI analysis requires 3 to 5 phone reference images.")
        missing = [path for path in request.phone_reference_paths if not path.exists()]
        if missing:
            raise AiProviderError(f"Phone reference images are missing: {missing}")
        if not request.cover_design.normalized_path.exists():
            raise AiProviderError("Cover design image is missing.")

    def _call_openai_analysis(self, request: GenerationRequest) -> dict[str, Any]:
        payload = self._build_analysis_payload(request)
        http_request = urllib.request.Request(
            self.ANALYSIS_ENDPOINT,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.config.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(http_request, timeout=self.config.timeout_seconds) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise AiProviderError(f"OpenAI HTTP error {exc.code}: {body}") from exc

    def _build_analysis_payload(self, request: GenerationRequest) -> dict[str, Any]:
        content: list[dict[str, Any]] = [{"type": "input_text", "text": self._analysis_prompt()}]
        for image_path in [*request.phone_reference_paths, request.cover_design.normalized_path]:
            encoded = base64.b64encode(image_path.read_bytes()).decode("ascii")
            content.append(
                {
                    "type": "input_image",
                    "image_url": f"data:image/png;base64,{encoded}",
                }
            )
        return {
            "model": self.config.preview_model,
            "input": [{"role": "user", "content": content}],
            "text": {"format": {"type": "json_object"}},
        }

    def _parse_analysis_response(self, response: dict[str, Any]) -> dict[str, Any]:
        text_chunks: list[str] = []
        for item in response.get("output", []):
            for content in item.get("content", []):
                if content.get("type") in {"output_text", "text"} and content.get("text"):
                    text_chunks.append(content["text"])
        if not text_chunks and response.get("output_text"):
            text_chunks.append(response["output_text"])
        if not text_chunks:
            raise AiProviderError("OpenAI returned no analysis text.")
        return self._json_from_text("\n".join(text_chunks), self.config.provider_name)

    def _analysis_prompt(self) -> str:
        return (
            "Analyze the phone reference images and cover design. Return ONLY JSON with keys "
            "phone, design, recommendations. Shape: "
            '{"phone":{"brand":"","model":"","color":"","camera_layout":"","camera_position":"","estimated_case_type":""},'
            '"design":{"orientation":"","dominant_colors":[],"transparent_background":false},'
            '"recommendations":{"best_camera_cutout":"","placement_notes":"","rendering_notes":""}}'
        )
