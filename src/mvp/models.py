from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
from uuid import uuid4

from src.composer.composition_models import CompositionResult
from src.generation.generation_models import GenerationResult
from src.preview.preview_models import PreviewResult as WorkflowPreviewResult
from src.vision.models import PhoneSession


DEFAULT_MARKETPLACE_SHOT_TYPES = [
    "hero_front",
    "angled_hero",
    "side_angle",
    "texture_closeup",
    "desk_lifestyle",
    "handheld_lifestyle",
    "flat_lay",
    "white_background",
    "social_square",
    "vertical_marketplace",
    "packaging_hero",
    "premium_detail",
]


@dataclass(frozen=True)
class CoverDesign:
    original_path: Path
    normalized_path: Path
    thumbnail_path: Path
    dimensions: tuple[int, int]
    has_alpha: bool
    mode: str
    format: Optional[str]


@dataclass(frozen=True)
class AnalysisResult:
    provider: str
    model: str
    reference_count: int
    analysis: dict[str, Any]
    analysis_path: Optional[Path]
    summary: str
    confidence: float
    created_at: datetime
    metadata: dict[str, Any] = field(default_factory=dict)


PhoneReferenceAnalysis = AnalysisResult


@dataclass(frozen=True)
class GenerationRequest:
    session_id: str
    phone_reference_paths: list[Path]
    cover_design: CoverDesign
    target_count: int
    shot_types: list[str]
    prompt: str
    provider: str
    preview_model: str
    final_model: str
    output_dir: Path
    session_working_dir: Path
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PreviewResult:
    preview_id: str
    image_path: Path
    provider: str
    model: str
    prompt: str
    status: str
    request_id: Optional[str]
    created_at: datetime
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class MarketplaceImage:
    image_id: str
    file_path: Path
    shot_type: str
    provider: str
    model: str
    prompt: str
    status: str
    request_id: Optional[str]
    dimensions: tuple[int, int]
    created_at: datetime
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class GenerationSession:
    phone_session: PhoneSession
    output_dir: Path
    session_id: str = field(default_factory=lambda: str(uuid4()))
    cover_design: Optional[CoverDesign] = None
    phone_analysis: Optional[AnalysisResult] = None
    generation_request: Optional[GenerationRequest] = None
    composition: Optional[CompositionResult] = None
    preview: Optional[WorkflowPreviewResult] = None
    generation_result: Optional[GenerationResult] = None
    marketplace_images: list[MarketplaceImage] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def touch(self) -> None:
        self.updated_at = datetime.now(timezone.utc)


@dataclass(frozen=True)
class GenerationManifest:
    schema_version: str
    session_id: str
    phone_session_id: str
    provider: str
    phone_reference_paths: list[Path]
    cover_design: Optional[CoverDesign]
    phone_analysis: Optional[AnalysisResult]
    composition: Optional[CompositionResult]
    preview: Optional[Any]
    generation_result: Optional[GenerationResult]
    marketplace_images: list[MarketplaceImage]
    output_dir: Path
    created_at: datetime
    updated_at: datetime
    errors: list[str] = field(default_factory=list)
