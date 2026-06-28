from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LightingPreset:
    name: str
    description: str


@dataclass(frozen=True)
class ShotPreset:
    name: str
    camera_angle: str
    background: str
    composition: str


LIGHTING_PRESETS: dict[str, LightingPreset] = {
    "Studio White": LightingPreset("Studio White", "even white studio lighting with soft product shadows"),
    "Soft Light": LightingPreset("Soft Light", "large diffused softbox lighting with gentle highlights"),
    "Premium Luxury": LightingPreset("Premium Luxury", "controlled premium highlights with rich contrast"),
    "Natural Daylight": LightingPreset("Natural Daylight", "natural window daylight with realistic reflections"),
    "Dark Premium": LightingPreset("Dark Premium", "dark premium studio lighting with precise rim highlights"),
}


SHOT_PRESETS: dict[str, ShotPreset] = {
    "Hero": ShotPreset("Hero", "front three-quarter hero angle", "clean premium marketplace background", "hero product view"),
    "Front": ShotPreset("Front", "straight-on front view", "white ecommerce background", "full phone cover visible"),
    "Back": ShotPreset("Back", "straight-on rear case view", "white ecommerce background", "camera cutout and cover design visible"),
    "Angled": ShotPreset("Angled", "angled three-quarter view", "subtle studio background", "depth and side edges visible"),
    "Close-up": ShotPreset("Close-up", "macro detail angle", "soft studio background", "design texture and camera cutout detail"),
    "Lifestyle": ShotPreset("Lifestyle", "natural lifestyle angle", "realistic desk or hand setting", "marketplace lifestyle context"),
    "Flat Lay": ShotPreset("Flat Lay", "top-down flat lay", "organized surface background", "case and design presented cleanly"),
    "Hand-held": ShotPreset("Hand-held", "hand-held product angle", "natural lifestyle background", "realistic scale and grip"),
    "Packaging": ShotPreset("Packaging", "front product packaging angle", "clean studio setup", "case with simple packaging context"),
    "Social": ShotPreset("Social", "social media square crop angle", "polished brand background", "scroll-stopping product composition"),
}


BACKGROUND_PRESETS = [
    "marketplace white",
    "soft studio",
    "premium dark",
    "natural desk",
    "lifestyle room",
    "brand color surface",
]


def get_lighting_preset(name: str) -> LightingPreset:
    try:
        return LIGHTING_PRESETS[name]
    except KeyError as exc:
        supported = ", ".join(LIGHTING_PRESETS)
        raise ValueError(f"Unsupported lighting preset '{name}'. Supported presets: {supported}.") from exc


def get_shot_preset(name: str) -> ShotPreset:
    try:
        return SHOT_PRESETS[name]
    except KeyError as exc:
        supported = ", ".join(SHOT_PRESETS)
        raise ValueError(f"Unsupported shot preset '{name}'. Supported presets: {supported}.") from exc

