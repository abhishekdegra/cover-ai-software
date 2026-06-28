from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

from loguru import logger

from src.prompts.prompt_builder import PromptBuilder


class PromptEngine:
    SCHEMA_VERSION = "prompt_manifest_v1"

    def __init__(self, builder: PromptBuilder | None = None) -> None:
        self.builder = builder or PromptBuilder()

    def build_prompt_manifest(
        self,
        session_id: str,
        analysis: dict[str, Any],
        composition: dict[str, Any],
        cover_design_metadata: dict[str, Any],
        prompt_dir: Path,
        marketplace_preset: str = "Amazon",
        shot_types: list[str] | None = None,
        lighting_preset: str = "Studio White",
        camera_angle: str | None = None,
        background_preset: str | None = None,
    ) -> dict[str, Any]:
        selected_shots = shot_types or [
            "Hero",
            "Front",
            "Back",
            "Angled",
            "Close-up",
            "Lifestyle",
            "Flat Lay",
            "Hand-held",
            "Packaging",
            "Social",
        ]
        prompts = self.builder.build_prompts(
            analysis=analysis,
            composition=composition,
            cover_design_metadata=cover_design_metadata,
            marketplace_preset=marketplace_preset,
            shot_types=selected_shots,
            lighting_preset=lighting_preset,
            camera_angle=camera_angle,
            background_preset=background_preset,
        )
        manifest = {
            "schema_version": self.SCHEMA_VERSION,
            "session_id": session_id,
            "created_at": datetime.now(timezone.utc),
            "marketplace_preset": marketplace_preset,
            "lighting_preset": lighting_preset,
            "camera_angle": camera_angle or "shot-specific",
            "background_preset": background_preset or "shot-specific",
            "shot_types": selected_shots,
            "cover_design_metadata": cover_design_metadata,
            "negative_prompts": prompts[0]["negative_prompts"] if prompts else [],
            "provider_instructions": prompts[0]["provider_instructions"] if prompts else [],
            "prompts": prompts,
        }
        self.save_prompt_manifest(prompt_dir / "prompt.json", manifest)
        return manifest

    def save_prompt_manifest(self, path: Path, manifest: dict[str, Any]) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self._json_safe(manifest), indent=2), encoding="utf-8")
        logger.info(f"Prompt manifest saved: {path}")
        return path

    def _json_safe(self, value: Any) -> Any:
        if isinstance(value, Path):
            return str(value)
        if isinstance(value, datetime):
            return value.isoformat()
        if isinstance(value, Enum):
            return value.value
        if is_dataclass(value):
            return {key: self._json_safe(item) for key, item in asdict(value).items()}
        if isinstance(value, dict):
            return {self._json_safe(key): self._json_safe(item) for key, item in value.items()}
        if isinstance(value, (list, tuple)):
            return [self._json_safe(item) for item in value]
        return value
