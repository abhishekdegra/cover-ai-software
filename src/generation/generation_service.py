from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.ai.provider import AiProviderProtocol
from src.generation.generation_engine import GenerationEngine
from src.generation.generation_models import GenerationJob, GenerationRequest, GenerationResult, SUPPORTED_SHOT_TYPES
from src.prompts.prompt_engine import PromptEngine


class GenerationService:
    def __init__(
        self,
        provider: AiProviderProtocol,
        prompt_engine: PromptEngine | None = None,
        engine: GenerationEngine | None = None,
    ) -> None:
        self.provider = provider
        self.prompt_engine = prompt_engine or PromptEngine()
        self.engine = engine or GenerationEngine(provider)

    def build_request(
        self,
        session_id: str,
        analysis_path: Path,
        composition_file: Path,
        cover_design_path: Path,
        approved_preview_path: Path,
        output_dir: Path,
        prompt_dir: Path | None = None,
        marketplace_preset: str = "Amazon",
        lighting_preset: str = "Studio White",
        camera_angle: str | None = None,
        background_preset: str | None = None,
    ) -> GenerationRequest:
        analysis = json.loads(analysis_path.read_text(encoding="utf-8"))
        composition = json.loads(composition_file.read_text(encoding="utf-8"))
        resolved_prompt_dir = prompt_dir or output_dir / "prompts"
        cover_design_metadata = self._cover_design_metadata(analysis, composition, cover_design_path)
        prompt_payload = self.prompt_engine.build_prompt_manifest(
            session_id=session_id,
            analysis=analysis,
            composition=composition,
            cover_design_metadata=cover_design_metadata,
            prompt_dir=resolved_prompt_dir,
            marketplace_preset=marketplace_preset,
            shot_types=SUPPORTED_SHOT_TYPES,
            lighting_preset=lighting_preset,
            camera_angle=camera_angle,
            background_preset=background_preset,
        )
        prompt_file = resolved_prompt_dir / "prompt.json"
        prompts = {
            prompt["shot_type"]: prompt["positive_prompt"]
            for prompt in prompt_payload.get("prompts", [])
        }
        return GenerationRequest(
            session_id=session_id,
            analysis=analysis,
            composition=composition,
            cover_design_path=cover_design_path,
            approved_preview_path=approved_preview_path,
            output_dir=output_dir,
            marketplace_style=marketplace_preset,
            shot_types=SUPPORTED_SHOT_TYPES,
            prompts=prompts,
            provider=self.provider.config.provider_name,
            model=self.provider.config.final_model,
            prompt_file=prompt_file,
            prompt_payload=prompt_payload,
            metadata={
                "marketplace_preset": marketplace_preset,
                "lighting_preset": lighting_preset,
                "camera_angle": camera_angle,
                "background_preset": background_preset,
            },
        )

    def generate(self, request: GenerationRequest) -> GenerationResult:
        return self.engine.run(GenerationJob.create(request))

    def _cover_design_metadata(
        self,
        analysis: dict[str, Any],
        composition: dict[str, Any],
        cover_design_path: Path,
    ) -> dict[str, Any]:
        width = None
        height = None
        dimensions = composition.get("design_dimensions")
        if isinstance(dimensions, list | tuple) and len(dimensions) >= 2:
            width, height = dimensions[0], dimensions[1]
        elif isinstance(dimensions, dict):
            width = dimensions.get("width")
            height = dimensions.get("height")

        design = analysis.get("design", {})
        analyzed_orientation = design.get("orientation")
        return {
            "normalized_design_file": str(cover_design_path),
            "dimensions": {
                "width": width,
                "height": height,
            },
            "transparent_background": bool(design.get("transparent_background", False)),
            "orientation": analyzed_orientation or self._orientation(width, height),
            "dominant_colors": design.get("dominant_colors", []),
        }

    def _orientation(self, width: Any, height: Any) -> str:
        if not isinstance(width, int | float) or not isinstance(height, int | float):
            return "unknown"
        if width > height:
            return "landscape"
        if height > width:
            return "portrait"
        return "square"
