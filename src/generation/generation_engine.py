from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageDraw, ImageOps

from src.ai.provider import AiProviderProtocol
from src.generation.generation_models import GeneratedImage, GenerationJob, GenerationResult, GenerationStatus
from src.generation.generation_storage import GenerationStorage


class GenerationEngine:
    def __init__(self, provider: AiProviderProtocol, storage: GenerationStorage | None = None) -> None:
        self.provider = provider
        self.storage = storage or GenerationStorage()

    def run(self, job: GenerationJob) -> GenerationResult:
        job.status = GenerationStatus.RUNNING
        job.started_at = datetime.now(timezone.utc)

        output_dir, images_dir = self.storage.prepare_output_dir(job.request.output_dir.parent, job.request.session_id)
        images = [
            self._create_placeholder_image(job, images_dir, shot_type, index)
            for index, shot_type in enumerate(job.request.shot_types[:10], start=1)
        ]

        job.status = GenerationStatus.COMPLETED
        job.completed_at = datetime.now(timezone.utc)
        result = GenerationResult(
            job_id=job.job_id,
            session_id=job.request.session_id,
            status=job.status,
            images=images,
            manifest_file=output_dir / "generation_manifest.json",
            output_dir=output_dir,
            created_at=job.created_at,
            completed_at=job.completed_at,
        )
        self.storage.save_manifest(result)
        return result

    def _create_placeholder_image(self, job: GenerationJob, images_dir: Path, shot_type: str, index: int) -> GeneratedImage:
        image_path = images_dir / f"{index:02d}_{self._slug(shot_type)}.png"
        canvas = Image.new("RGB", (1400, 1400), (242, 242, 238))
        draw = ImageDraw.Draw(canvas)
        draw.rounded_rectangle((455, 180, 945, 1220), radius=92, fill=(28, 29, 34), outline=(10, 10, 12), width=10)

        cover_path = job.request.cover_design_path
        if cover_path.exists():
            with Image.open(cover_path) as design:
                normalized = ImageOps.exif_transpose(design).convert("RGB")
                normalized.thumbnail((410, 760), Image.Resampling.LANCZOS)
                canvas.paste(normalized, (700 - normalized.width // 2, 700 - normalized.height // 2))

        draw.text((60, 60), f"Mock Marketplace Image {index}/10", fill=(35, 35, 35))
        draw.text((60, 100), f"Shot: {shot_type}", fill=(35, 35, 35))
        draw.text((60, 1340), "Placeholder only - no AI generation", fill=(35, 35, 35))
        canvas.save(image_path, format="PNG", optimize=True)

        return GeneratedImage(
            image_id=str(uuid4()),
            file_path=image_path,
            shot_type=shot_type,
            prompt=job.request.prompts[shot_type],
            provider=self.provider.config.provider_name,
            model=self.provider.config.final_model,
            dimensions=canvas.size,
            status=GenerationStatus.COMPLETED,
            created_at=datetime.now(timezone.utc),
            metadata={"mock_output": True},
        )

    def _slug(self, value: str) -> str:
        return value.lower().replace("-", "").replace(" ", "_")
