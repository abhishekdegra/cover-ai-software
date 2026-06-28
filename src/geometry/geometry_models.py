from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass(frozen=True)
class Point:
    x: float
    y: float


@dataclass(frozen=True)
class BoundingBox:
    x: float
    y: float
    width: float
    height: float


@dataclass(frozen=True)
class Detection:
    detected: bool
    confidence: float
    box: Optional[BoundingBox] = None
    points: list[Point] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class DeviceGeometry:
    session_id: str
    device_outline: Detection
    camera: Detection
    flash: Detection
    buttons: list[Detection]
    speaker: Detection
    charging_port: Detection
    corners: Detection
    estimated_dimensions: Detection
    estimated_thickness: Detection
    confidence: float
    geometry_file: str

