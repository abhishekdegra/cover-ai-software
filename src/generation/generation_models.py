from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any
from uuid import uuid4


class GenerationStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


SUPPORTED_SHOT_TYPES = [
    "Hero",
    "Front",
    "Back",
    "Angled",
    "Close-up",
    "Lifestyle",
    "Flat Lay",
    "Hand-held",
    "Packaging",
    "Social",
]


@dataclass(frozen=True)
class GenerationRequest:
    session_id: str
    analysis: dict[str, Any]
    composition: dict[str, Any]
    cover_design_path: Path
    approved_preview_path: Path
    output_dir: Path
    marketplace_style: str
    shot_types: list[str]
    prompts: dict[str, str]
    provider: str
    model: str
    prompt_file: Path | None = None
    prompt_payload: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class GenerationJob:
    job_id: str
    request: GenerationRequest
    status: GenerationStatus = GenerationStatus.PENDING
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error: str | None = None

    @classmethod
    def create(cls, request: GenerationRequest) -> "GenerationJob":
        return cls(job_id=str(uuid4()), request=request)


@dataclass(frozen=True)
class GeneratedImage:
    image_id: str
    file_path: Path
    shot_type: str
    prompt: str
    provider: str
    model: str
    dimensions: tuple[int, int]
    status: GenerationStatus
    created_at: datetime
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class GenerationResult:
    job_id: str
    session_id: str
    status: GenerationStatus
    images: list[GeneratedImage]
    manifest_file: Path
    output_dir: Path
    created_at: datetime
    completed_at: datetime
    error: str | None = None
