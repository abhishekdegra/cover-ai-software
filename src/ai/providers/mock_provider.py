from __future__ import annotations

import shutil
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageDraw, ImageOps

from src.ai.provider import AiProviderConfig
from src.mvp.models import AnalysisResult, GenerationRequest, MarketplaceImage, PreviewResult


class MockProvider:
    def __init__(self, config: AiProviderConfig | None = None) -> None:
        self.config = config or AiProviderConfig.from_settings("mock")
        self.validate_configuration()

    def validate_configuration(self) -> None:
        self.config.validate(require_api_key=False)

    def analyze_phone_references(self, request: GenerationRequest) -> AnalysisResult:
        analysis = {
            "phone": {
                "brand": "unknown",
                "model": "unknown",
                "color": "unknown",
                "camera_layout": "unknown",
                "camera_position": "unknown",
                "estimated_case_type": "standard protective case",
            },
            "design": {
                "orientation": "unknown",
                "dominant_colors": [],
                "transparent_background": request.cover_design.has_alpha,
            },
            "recommendations": {
                "best_camera_cutout": "Use uploaded phone references for camera cutout planning.",
                "placement_notes": "Center the design on the rear case surface.",
                "rendering_notes": "Mock analysis only; no AI vision was used.",
            },
        }
        analysis_path = request.session_working_dir / "analysis.json"
        analysis_path.write_text(json.dumps(analysis, indent=2), encoding="utf-8")

        return AnalysisResult(
            provider=self.config.provider_name,
            model=self.config.preview_model,
            reference_count=len(request.phone_reference_paths),
            analysis=analysis,
            analysis_path=analysis_path,
            summary="Mock analysis: phone references accepted for MVP workflow testing.",
            confidence=1.0 if len(request.phone_reference_paths) >= 3 else 0.5,
            created_at=datetime.now(timezone.utc),
        )

    def generate_preview(self, request: GenerationRequest) -> PreviewResult:
        preview_dir = request.output_dir / "preview"
        preview_dir.mkdir(parents=True, exist_ok=True)
        preview_path = preview_dir / "preview_mock.png"
        self._create_mock_preview(request.cover_design.normalized_path, preview_path)

        return PreviewResult(
            preview_id=str(uuid4()),
            image_path=preview_path,
            provider=self.config.provider_name,
            model=self.config.preview_model,
            prompt=request.prompt,
            status="completed",
            request_id=f"mock-preview-{uuid4()}",
            created_at=datetime.now(timezone.utc),
            metadata={"phone_references": len(request.phone_reference_paths)},
        )

    def generate_marketplace_batch(self, request: GenerationRequest) -> list[MarketplaceImage]:
        images_dir = request.output_dir / "images"
        images_dir.mkdir(parents=True, exist_ok=True)
        results: list[MarketplaceImage] = []

        for index, shot_type in enumerate(request.shot_types[: request.target_count], start=1):
            output_path = images_dir / f"{index:02d}_{shot_type}.png"
            shutil.copy2(request.cover_design.normalized_path, output_path)
            results.append(
                MarketplaceImage(
                    image_id=str(uuid4()),
                    file_path=output_path,
                    shot_type=shot_type,
                    provider=self.config.provider_name,
                    model=self.config.final_model,
                    prompt=request.prompt,
                    status="completed",
                    request_id=f"mock-final-{uuid4()}",
                    dimensions=self._image_dimensions(output_path),
                    created_at=datetime.now(timezone.utc),
                    metadata={"mock_output": True},
                )
            )

        return results

    def _create_mock_preview(self, design_path: Path, output_path: Path) -> None:
        canvas = Image.new("RGB", (1024, 1024), (238, 238, 238))
        draw = ImageDraw.Draw(canvas)
        draw.rounded_rectangle((318, 96, 706, 928), radius=72, fill=(28, 28, 34), outline=(12, 12, 16), width=8)

        with Image.open(design_path) as design:
            normalized = ImageOps.exif_transpose(design).convert("RGB")
            normalized.thumbnail((320, 640), Image.Resampling.LANCZOS)
            x = 512 - normalized.width // 2
            y = 512 - normalized.height // 2
            canvas.paste(normalized, (x, y))

        draw.text((32, 32), "Mock Preview - no AI generation", fill=(40, 40, 40))
        canvas.save(output_path, format="PNG", optimize=True)

    def _image_dimensions(self, image_path: Path) -> tuple[int, int]:
        with Image.open(image_path) as image:
            return image.size
