from __future__ import annotations

import json
import shutil
from dataclasses import asdict, is_dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

from src.preview.preview_models import PreviewResult


class PreviewStorage:
    def prepare_preview_dir(self, session_working_dir: Path) -> Path:
        preview_dir = session_working_dir / "preview"
        preview_dir.mkdir(parents=True, exist_ok=True)
        return preview_dir

    def save_preview_image(self, source_image: Path, preview_dir: Path) -> Path:
        preview_file = preview_dir / "preview.png"
        shutil.copy2(source_image, preview_file)
        return preview_file

    def save_preview_json(self, result: PreviewResult) -> Path:
        result.preview_json.write_text(json.dumps(self._json_safe(result), indent=2), encoding="utf-8")
        return result.preview_json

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
