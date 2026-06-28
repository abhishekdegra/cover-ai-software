from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, TYPE_CHECKING
from uuid import uuid4

if TYPE_CHECKING:
    from src.composer.composition_models import CompositionResult
    from src.mvp.models import GenerationRequest


class PreviewStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    APPROVED = "approved"
    REGENERATED = "regenerated"
    FAILED = "failed"


@dataclass(frozen=True)
class PreviewRequest:
    session_id: str
    generation_request: "GenerationRequest"
    composition: "CompositionResult"
    preview_dir: Path
    prompt: str
    attempt: int = 1
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PreviewResult:
    preview_id: str
    session_id: str
    status: PreviewStatus
    preview_file: Path
    preview_json: Path
    provider: str
    model: str
    prompt: str
    attempt: int
    approved: bool = False
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class PreviewHistory:
    session_id: str
    previews: list[PreviewResult] = field(default_factory=list)

    def add(self, result: PreviewResult) -> None:
        self.previews.append(result)

    @property
    def latest(self) -> PreviewResult | None:
        return self.previews[-1] if self.previews else None

    @property
    def next_attempt(self) -> int:
        return len(self.previews) + 1


def new_preview_id() -> str:
    return str(uuid4())
