from __future__ import annotations

import shutil
from pathlib import Path
from typing import TYPE_CHECKING

from PIL import Image, ImageOps

from src.composer.composition_models import CoverTemplate

if TYPE_CHECKING:
    from src.mvp.models import CoverDesign


class DesignMapper:
    MIN_RESOLUTION = (512, 512)
    MAX_RESOLUTION = (1800, 1800)

    def validate_resolution(self, cover_design: "CoverDesign") -> None:
        width, height = cover_design.dimensions
        min_width, min_height = self.MIN_RESOLUTION
        if width < min_width or height < min_height:
            raise ValueError(
                f"Cover design resolution must be at least {min_width}x{min_height}; got {width}x{height}."
            )

    def prepare_design_files(self, cover_design: "CoverDesign", composition_dir: Path) -> tuple[Path, Path, tuple[int, int]]:
        composition_dir.mkdir(parents=True, exist_ok=True)
        design_file = composition_dir / "design.png"
        normalized_design_file = composition_dir / "normalized_design.png"

        shutil.copy2(cover_design.normalized_path, design_file)

        with Image.open(cover_design.normalized_path) as image:
            corrected = ImageOps.exif_transpose(image)
            normalized = corrected.convert("RGBA" if cover_design.has_alpha else "RGB")
            normalized.thumbnail(self.MAX_RESOLUTION, Image.Resampling.LANCZOS)
            normalized.save(normalized_design_file, format="PNG", optimize=True)
            dimensions = normalized.size

        return design_file, normalized_design_file, dimensions

    def build_mapping_payload(
        self,
        template: CoverTemplate,
        normalized_design_file: Path,
        design_dimensions: tuple[int, int],
    ) -> dict[str, object]:
        return {
            "design_asset": str(normalized_design_file),
            "design_dimensions": {
                "width": design_dimensions[0],
                "height": design_dimensions[1],
            },
            "placement": {
                "mode": "fit_within_safe_area",
                "safe_area": template.safe_area,
                "preserve_aspect_ratio": True,
                "allow_crop": False,
            },
            "case_template": {
                "case_type": template.case_type,
                "camera_cutout": template.camera_cutout,
                "placement_notes": template.placement_notes,
                "provider_notes": template.provider_notes,
            },
        }
