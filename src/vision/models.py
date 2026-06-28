from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, Optional
from uuid import uuid4


class PhoneView(str, Enum):
    FRONT = "front"
    BACK = "back"
    LEFT = "left"
    RIGHT = "right"
    BOTTOM = "bottom"

    @property
    def label(self) -> str:
        return self.value.title()


@dataclass(frozen=True)
class StoredImage:
    view: PhoneView
    source_path: Path
    processed_path: Path
    thumbnail_path: Path
    original_size: tuple[int, int]
    processed_size: tuple[int, int]
    mode: str
    format: Optional[str]


@dataclass(frozen=True)
class VisionResult:
    view: PhoneView
    analysis: Dict[str, Any]
    stored_image: StoredImage


@dataclass
class PhoneSession:
    session_id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    working_dir: Path = Path()
    metadata_file: Path = Path()
    thumbnail_dir: Path = Path()
    processed_dir: Path = Path()
    images: Dict[PhoneView, StoredImage] = field(default_factory=dict)
    analysis: Dict[PhoneView, Dict[str, Any]] = field(default_factory=dict)

    @property
    def has_required_back_image(self) -> bool:
        return PhoneView.BACK in self.images

    @property
    def uploaded_views(self) -> list[str]:
        return [view.value for view in self.images]

