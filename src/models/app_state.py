from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

from src.geometry.geometry_models import DeviceGeometry
from src.mvp.models import GenerationSession
from src.vision.models import PhoneSession


@dataclass
class AppState:
    phone_images: List[Path] = field(default_factory=list)
    phone_session: Optional[PhoneSession] = None
    geometry: Optional[DeviceGeometry] = None
    generation_session: Optional[GenerationSession] = None
    cover_image: Optional[Path] = None
    output_dir: Path = Path("output")
    temp_dir: Path = Path("temp")
    logs_dir: Path = Path("logs")

    @property
    def phone_images_count(self) -> int:
        return len(self.phone_images)

    @property
    def design_uploaded(self) -> bool:
        return self.cover_image is not None

    def add_phone_images(self, image_paths: List[Path]) -> List[Path]:
        added_paths = []
        for path in image_paths:
            if path not in self.phone_images:
                self.phone_images.append(path)
                added_paths.append(path)
        return added_paths

    def set_cover_image(self, image_path: Path) -> None:
        self.cover_image = image_path

    def set_phone_session(self, session: PhoneSession) -> None:
        self.phone_session = session
        self.phone_images = []
        self.geometry = None
        self.generation_session = None

    def set_geometry(self, geometry: DeviceGeometry) -> None:
        self.geometry = geometry
