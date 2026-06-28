from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class GalleryImage:
    image_id: str
    file_path: Path
    image_type: str
    title: str
    provider: str
    model: str
    dimensions: tuple[int, int] | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Gallery:
    session_id: str
    preview: GalleryImage | None
    images: list[GalleryImage]
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def all_images(self) -> list[GalleryImage]:
        if self.preview is None:
            return self.images
        return [self.preview, *self.images]

    @property
    def image_count(self) -> int:
        return len(self.images)

