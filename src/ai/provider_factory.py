from __future__ import annotations

from loguru import logger

from config import settings
from src.ai.provider import AiProviderConfig, AiProviderError, AiProviderProtocol
from src.ai.providers.bfl_provider import BflProvider
from src.ai.providers.gemini_provider import GeminiProvider
from src.ai.providers.mock_provider import MockProvider
from src.ai.providers.openai_provider import OpenAiProvider


class ProviderFactory:
    PROVIDER_ORDER = ("gemini", "openai", "bfl")
    PROVIDERS = {
        "gemini": GeminiProvider,
        "openai": OpenAiProvider,
        "bfl": BflProvider,
        "mock": MockProvider,
    }

    @classmethod
    def create_provider(cls, preferred_provider: str | None = None) -> AiProviderProtocol:
        requested = (preferred_provider or settings.AI_PROVIDER or "auto").strip().lower()
        if requested == "mock":
            return MockProvider()

        if requested not in {"auto", *cls.PROVIDERS}:
            logger.warning(f"Unsupported AI provider '{requested}'. Falling back to automatic provider selection.")

        ordered_names = cls._ordered_provider_names(requested)
        for provider_name in ordered_names:
            config = AiProviderConfig.from_settings(provider_name)
            if not config.api_key:
                logger.info(f"{provider_name} provider not configured; missing API key.")
                continue
            try:
                provider = cls.PROVIDERS[provider_name](config)
            except AiProviderError as exc:
                logger.warning(f"{provider_name} provider validation failed: {exc}")
                continue
            logger.info(f"Selected AI provider: {provider.config.provider_name}")
            return provider

        logger.info("No configured AI provider found. Using MockProvider; no external AI calls will be made.")
        return MockProvider()

    @classmethod
    def _ordered_provider_names(cls, requested: str) -> tuple[str, ...]:
        if requested in cls.PROVIDER_ORDER:
            remaining = tuple(name for name in cls.PROVIDER_ORDER if name != requested)
            return (requested, *remaining)
        return cls.PROVIDER_ORDER

