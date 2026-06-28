from __future__ import annotations

import shutil
from pathlib import Path

from PIL import Image, ImageOps

from src.mvp.models import CoverDesign
from src.services.file_service import FileService


class MvpAssetService:
    def __init__(self, design_max_size: tuple[int, int] = (1600, 1600), thumbnail_size: tuple[int, int] = (240, 240)) -> None:
        self.design_max_size = design_max_size
        self.thumbnail_size = thumbnail_size

    def load_cover_design(self, source_path: Path, session_working_dir: Path) -> CoverDesign:
        if not FileService.validate_image_file(source_path):
            raise ValueError(f"Invalid cover design image: {source_path}")

        design_dir = session_working_dir / "design"
        design_dir.mkdir(parents=True, exist_ok=True)

        source_copy = design_dir / f"source{source_path.suffix.lower()}"
        shutil.copy2(source_path, source_copy)

        with Image.open(source_path) as image:
            image_format = image.format
            corrected = ImageOps.exif_transpose(image)
            has_alpha = corrected.mode in ("RGBA", "LA") or "transparency" in corrected.info
            normalized = corrected.convert("RGBA" if has_alpha else "RGB")
            normalized.thumbnail(self.design_max_size, Image.Resampling.LANCZOS)

            normalized_path = design_dir / "cover_design.png"
            thumbnail_path = design_dir / "cover_design_thumbnail.png"
            normalized.save(normalized_path, format="PNG", optimize=True)

            thumbnail = normalized.copy()
            thumbnail.thumbnail(self.thumbnail_size, Image.Resampling.LANCZOS)
            thumbnail.save(thumbnail_path, format="PNG", optimize=True)

        return CoverDesign(
            original_path=source_copy,
            normalized_path=normalized_path,
            thumbnail_path=thumbnail_path,
            dimensions=normalized.size,
            has_alpha=has_alpha,
            mode=normalized.mode,
            format=image_format,
        )
