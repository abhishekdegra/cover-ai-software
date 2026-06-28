from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from src.ai.provider import AiProviderConfig
from src.ai.providers.common import ProviderSafetyMixin
from src.ai.providers.mock_provider import MockProvider
from src.mvp.models import AnalysisResult, GenerationRequest, MarketplaceImage, PreviewResult


class BflProvider(ProviderSafetyMixin):
    GENERATION_ENDPOINT = "https://api.bfl.ai/v1/flux-pro-1.1"

    def __init__(self, config: AiProviderConfig | None = None) -> None:
        self.config = config or AiProviderConfig.from_settings("bfl")
        self.validate_configuration()

    def validate_configuration(self) -> None:
        self.config.validate(require_api_key=False)

    def analyze_phone_references(self, request: GenerationRequest) -> AnalysisResult:
        if not self.config.api_key:
            return self._not_configured_analysis(request)
        result = self._not_configured_analysis(request)
        return AnalysisResult(
            provider=self.config.provider_name,
            model=self.config.preview_model,
            reference_count=result.reference_count,
            analysis={
                **result.analysis,
                "status": "analysis_not_supported",
                "message": "BFL is configured for future image generation, not phone-understanding analysis.",
            },
            analysis_path=result.analysis_path,
            summary="BFL phone analysis is not supported; use Gemini or OpenAI for analysis.",
            confidence=0.0,
            created_at=result.created_at,
            metadata={"status": "analysis_not_supported", "api_call_made": False},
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
            metadata={
                "real_image_generation": False,
                "placeholder_provider": "mock",
                "provider_payload": self._build_generation_payload(request),
            },
        )

    def generate_marketplace_batch(self, request: GenerationRequest) -> list[MarketplaceImage]:
        if not self.config.api_key:
            return []
        return []

    def _build_generation_payload(self, request: GenerationRequest) -> dict[str, Any]:
        prompts = request.prompt_payload.get("prompts", []) if hasattr(request, "prompt_payload") else []
        prompt_text = prompts[0]["positive_prompt"] if prompts else request.prompt
        return {
            "model": self.config.final_model,
            "prompt": prompt_text,
            "negative_prompt": ", ".join(request.prompt_payload.get("negative_prompts", []))
            if hasattr(request, "prompt_payload")
            else "",
            "session_id": request.session_id,
            "output_count": request.target_count,
        }

    def _call_bfl_generation(self, payload: dict[str, Any]) -> dict[str, Any]:
        http_request = urllib.request.Request(
            self.GENERATION_ENDPOINT,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "x-key": self.config.api_key,
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urllib.request.urlopen(http_request, timeout=self.config.timeout_seconds) as response:
            return json.loads(response.read().decode("utf-8"))
