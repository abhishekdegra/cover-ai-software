from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

from src.generation.generation_models import GenerationResult


class GenerationStorage:
    def prepare_output_dir(self, output_root: Path, session_id: str) -> tuple[Path, Path]:
        output_dir = output_root / session_id
        images_dir = output_dir / "images"
        images_dir.mkdir(parents=True, exist_ok=True)
        return output_dir, images_dir

    def save_manifest(self, result: GenerationResult) -> Path:
        result.manifest_file.write_text(json.dumps(self._json_safe(result), indent=2), encoding="utf-8")
        return result.manifest_file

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
