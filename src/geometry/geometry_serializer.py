from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from enum import Enum
from pathlib import Path
from typing import Any

from src.geometry.geometry_models import DeviceGeometry


class GeometrySerializer:
    def save(self, geometry: DeviceGeometry, output_path: Path) -> None:
        output_path.write_text(json.dumps(self.to_dict(geometry), indent=2), encoding="utf-8")

    def to_dict(self, geometry: DeviceGeometry) -> dict[str, Any]:
        return self._json_safe(geometry)

    def _json_safe(self, value: Any) -> Any:
        if isinstance(value, Path):
            return str(value)
        if isinstance(value, Enum):
            return value.value
        if is_dataclass(value):
            return {key: self._json_safe(item) for key, item in asdict(value).items()}
        if isinstance(value, dict):
            return {self._json_safe(key): self._json_safe(item) for key, item in value.items()}
        if isinstance(value, (list, tuple)):
            return [self._json_safe(item) for item in value]
        return value

