from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from src.mvp.models import CoverDesign


@dataclass(frozen=True)
class CoverTemplate:
    case_type: str
    camera_cutout: str
    placement_notes: str
    safe_area: dict[str, float]
    provider_notes: str


@dataclass(frozen=True)
class CompositionRequest:
    session_id: str
    phone_reference_paths: list[Path]
    cover_design: "CoverDesign"
    analysis_path: Path
    analysis: dict[str, Any]
    composition_dir: Path
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(frozen=True)
class CompositionResult:
    session_id: str
    composition_dir: Path
    composition_file: Path
    design_file: Path
    normalized_design_file: Path
    provider_payload_file: Path
    template: CoverTemplate
    design_dimensions: tuple[int, int]
    ready_for_ai_provider: bool
    created_at: datetime
    metadata: dict[str, Any] = field(default_factory=dict)
