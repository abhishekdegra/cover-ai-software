from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, TYPE_CHECKING

from config import settings

if TYPE_CHECKING:
    from src.mvp.models import AnalysisResult, GenerationRequest, MarketplaceImage, PreviewResult


class AiProviderError(RuntimeError):
    pass


@dataclass(frozen=True)
class AiProviderConfig:
    provider_name: str
    preview_model: str
    final_model: str
    api_key: str = ""
    timeout_seconds: int = 60
    max_retries: int = 2
    status_message: str = ""

    @classmethod
    def from_settings(cls, provider_name: str | None = None) -> "AiProviderConfig":
        selected_provider = (provider_name or settings.AI_PROVIDER).strip().lower()
        api_keys = {
            "mock": "",
            "gemini": settings.GEMINI_API_KEY,
            "openai": settings.OPENAI_API_KEY,
            "bfl": settings.BFL_API_KEY,
        }
        if selected_provider not in api_keys:
            raise AiProviderError(f"Unsupported AI provider: {selected_provider}")

        return cls(
            provider_name=selected_provider,
            preview_model=settings.AI_PREVIEW_MODEL,
            final_model=settings.AI_FINAL_MODEL,
            api_key=api_keys[selected_provider],
            timeout_seconds=settings.AI_TIMEOUT_SECONDS,
            max_retries=settings.AI_MAX_RETRIES,
            status_message="configured" if api_keys[selected_provider] or selected_provider == "mock" else "not configured",
        )

    @property
    def is_configured(self) -> bool:
        return self.provider_name == "mock" or bool(self.api_key)

    def validate(self, require_api_key: bool = True) -> None:
        if not self.provider_name:
            raise AiProviderError("AI provider name is required.")
        if not self.preview_model:
            raise AiProviderError("AI preview model is required.")
        if not self.final_model:
            raise AiProviderError("AI final model is required.")
        if require_api_key and not self.api_key:
            raise AiProviderError(f"API key is required for provider: {self.provider_name}")


class AiProviderProtocol(Protocol):
    config: AiProviderConfig

    def validate_configuration(self) -> None:
        ...

    def analyze_phone_references(self, request: "GenerationRequest") -> "AnalysisResult":
        ...

    def generate_preview(self, request: "GenerationRequest") -> "PreviewResult":
        ...

    def generate_marketplace_batch(self, request: "GenerationRequest") -> list["MarketplaceImage"]:
        ...
