from __future__ import annotations

import shutil
from pathlib import Path

from PIL import Image, ImageOps

from src.services.file_service import FileService
from src.vision.models import PhoneView, StoredImage


class ImageProcessor:
    def __init__(self, max_size: tuple[int, int] = (1600, 1600), thumbnail_size: tuple[int, int] = (220, 220)) -> None:
        self.max_size = max_size
        self.thumbnail_size = thumbnail_size

    def process(
        self,
        source_path: Path,
        view: PhoneView,
        processed_dir: Path,
        thumbnail_dir: Path,
    ) -> StoredImage:
        if not FileService.validate_image_file(source_path):
            raise ValueError(f"Unsupported or invalid image file: {source_path}")

        processed_dir.mkdir(parents=True, exist_ok=True)
        thumbnail_dir.mkdir(parents=True, exist_ok=True)

        with Image.open(source_path) as image:
            original_size = image.size
            image_format = image.format
            corrected = ImageOps.exif_transpose(image)
            normalized = corrected.convert("RGB")
            normalized.thumbnail(self.max_size, Image.Resampling.LANCZOS)

            processed_path = processed_dir / f"{view.value}.png"
            thumbnail_path = thumbnail_dir / f"{view.value}.png"
            normalized.save(processed_path, format="PNG", optimize=True)

            thumbnail = normalized.copy()
            thumbnail.thumbnail(self.thumbnail_size, Image.Resampling.LANCZOS)
            thumbnail.save(thumbnail_path, format="PNG", optimize=True)

        source_copy_path = processed_dir.parent / "source" / f"{view.value}{source_path.suffix.lower()}"
        source_copy_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path, source_copy_path)

        return StoredImage(
            view=view,
            source_path=source_copy_path,
            processed_path=processed_path,
            thumbnail_path=thumbnail_path,
            original_size=original_size,
            processed_size=normalized.size,
            mode="RGB",
            format=image_format,
        )

