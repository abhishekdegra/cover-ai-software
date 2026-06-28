from __future__ import annotations

from src.ai.provider import AiProviderProtocol
from src.preview.preview_engine import PreviewEngine
from src.preview.preview_models import PreviewHistory, PreviewRequest, PreviewResult
from src.preview.preview_storage import PreviewStorage


class PreviewService:
    def __init__(self, provider: AiProviderProtocol, storage: PreviewStorage | None = None) -> None:
        self.storage = storage or PreviewStorage()
        self.engine = PreviewEngine(provider, self.storage)
        self.history_by_session: dict[str, PreviewHistory] = {}

    def build_request(self, generation_request, composition, prompt: str | None = None) -> PreviewRequest:
        preview_dir = self.storage.prepare_preview_dir(generation_request.session_working_dir)
        history = self.history_by_session.setdefault(
            generation_request.session_id,
            PreviewHistory(session_id=generation_request.session_id),
        )
        return PreviewRequest(
            session_id=generation_request.session_id,
            generation_request=generation_request,
            composition=composition,
            preview_dir=preview_dir,
            prompt=prompt or generation_request.prompt,
            attempt=history.next_attempt,
        )

    def generate_preview(self, request: PreviewRequest) -> PreviewResult:
        result = self.engine.generate(request)
        history = self.history_by_session.setdefault(request.session_id, PreviewHistory(session_id=request.session_id))
        history.add(result)
        return result

    def approve_preview(self, result: PreviewResult) -> PreviewResult:
        approved = self.engine.approve(result)
        history = self.history_by_session.setdefault(result.session_id, PreviewHistory(session_id=result.session_id))
        if history.previews:
            history.previews[-1] = approved
        else:
            history.add(approved)
        return approved
