from __future__ import annotations

from datetime import datetime, timezone

from src.ai.provider import AiProviderProtocol
from src.preview.preview_models import PreviewRequest, PreviewResult, PreviewStatus, new_preview_id
from src.preview.preview_storage import PreviewStorage


class PreviewEngine:
    def __init__(self, provider: AiProviderProtocol, storage: PreviewStorage | None = None) -> None:
        self.provider = provider
        self.storage = storage or PreviewStorage()

    def generate(self, request: PreviewRequest) -> PreviewResult:
        provider_result = self.provider.generate_preview(request.generation_request)
        preview_file = self.storage.save_preview_image(provider_result.image_path, request.preview_dir)
        result = PreviewResult(
            preview_id=new_preview_id(),
            session_id=request.session_id,
            status=PreviewStatus.COMPLETED,
            preview_file=preview_file,
            preview_json=request.preview_dir / "preview.json",
            provider=provider_result.provider,
            model=provider_result.model,
            prompt=request.prompt,
            attempt=request.attempt,
            approved=False,
            created_at=datetime.now(timezone.utc),
            metadata={
                "source_preview": str(provider_result.image_path),
                "composition_file": str(request.composition.composition_file),
                "provider_request_id": provider_result.request_id,
            },
        )
        self.storage.save_preview_json(result)
        return result

    def approve(self, result: PreviewResult) -> PreviewResult:
        approved = PreviewResult(
            preview_id=result.preview_id,
            session_id=result.session_id,
            status=PreviewStatus.APPROVED,
            preview_file=result.preview_file,
            preview_json=result.preview_json,
            provider=result.provider,
            model=result.model,
            prompt=result.prompt,
            attempt=result.attempt,
            approved=True,
            created_at=result.created_at,
            metadata=result.metadata,
        )
        self.storage.save_preview_json(approved)
        return approved
