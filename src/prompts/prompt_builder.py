from __future__ import annotations

from typing import Any

from src.prompts.marketplace_presets import get_marketplace_preset
from src.prompts.negative_prompts import NegativePromptLibrary
from src.prompts.prompt_templates import PROMPT_TEMPLATE, PROVIDER_INSTRUCTIONS
from src.prompts.style_library import get_lighting_preset, get_shot_preset


class PromptBuilder:
    def __init__(self, negative_library: NegativePromptLibrary | None = None) -> None:
        self.negative_library = negative_library or NegativePromptLibrary()

    def build_prompts(
        self,
        analysis: dict[str, Any],
        composition: dict[str, Any],
        cover_design_metadata: dict[str, Any],
        marketplace_preset: str,
        shot_types: list[str],
        lighting_preset: str,
        camera_angle: str | None = None,
        background_preset: str | None = None,
    ) -> list[dict[str, Any]]:
        return [
            self.build_prompt(
                analysis=analysis,
                composition=composition,
                cover_design_metadata=cover_design_metadata,
                marketplace_preset=marketplace_preset,
                shot_type=shot_type,
                lighting_preset=lighting_preset,
                camera_angle=camera_angle,
                background_preset=background_preset,
            )
            for shot_type in shot_types
        ]

    def build_prompt(
        self,
        analysis: dict[str, Any],
        composition: dict[str, Any],
        cover_design_metadata: dict[str, Any],
        marketplace_preset: str,
        shot_type: str,
        lighting_preset: str,
        camera_angle: str | None = None,
        background_preset: str | None = None,
    ) -> dict[str, Any]:
        marketplace = get_marketplace_preset(marketplace_preset)
        lighting = get_lighting_preset(lighting_preset)
        shot = get_shot_preset(shot_type)

        phone = analysis.get("phone", {})
        design = analysis.get("design", {})
        recommendations = analysis.get("recommendations", {})
        template = composition.get("template", {})

        resolved_camera_angle = camera_angle or shot.camera_angle
        resolved_background = background_preset or shot.background or marketplace.background
        positive_prompt = PROMPT_TEMPLATE.format(
            marketplace_name=marketplace.name,
            marketplace_goal=marketplace.goal,
            shot_type=shot.name,
            camera_angle=resolved_camera_angle,
            lighting=lighting.description,
            background=resolved_background,
            phone_description=self._phone_description(phone),
            case_type=template.get("case_type", phone.get("estimated_case_type", "standard protective case")),
            camera_cutout=template.get("camera_cutout", recommendations.get("best_camera_cutout", "")),
            design_description=self._design_description(design, cover_design_metadata),
            placement_notes=recommendations.get("placement_notes", ""),
            rendering_notes=recommendations.get("rendering_notes", ""),
            composition_notes=f"{shot.composition}; {marketplace.framing}; {marketplace.quality_bar}",
        )

        return {
            "shot_type": shot.name,
            "marketplace_preset": marketplace.name,
            "lighting_preset": lighting.name,
            "camera_angle": resolved_camera_angle,
            "background_preset": resolved_background,
            "positive_prompt": positive_prompt,
            "negative_prompt": self.negative_library.as_text(),
            "negative_prompts": self.negative_library.build(),
            "provider_instructions": PROVIDER_INSTRUCTIONS,
            "metadata": {
                "phone": phone,
                "design": design,
                "cover_design": cover_design_metadata,
            },
        }

    def _phone_description(self, phone: dict[str, Any]) -> str:
        brand = phone.get("brand") or "unknown brand"
        model = phone.get("model") or "unknown model"
        color = phone.get("color") or "unknown color"
        camera_layout = phone.get("camera_layout") or "camera layout from references"
        camera_position = phone.get("camera_position") or "camera position from references"
        return f"{brand} {model}, {color}, {camera_layout}, {camera_position}"

    def _design_description(self, design: dict[str, Any], cover_design_metadata: dict[str, Any]) -> str:
        colors = design.get("dominant_colors") or cover_design_metadata.get("dominant_colors") or []
        colors_text = ", ".join(str(color) for color in colors) if colors else "colors from uploaded design"
        transparency = "transparent background" if cover_design_metadata.get("transparent_background") else "opaque background"
        orientation = design.get("orientation") or cover_design_metadata.get("orientation") or "orientation from uploaded design"
        dimensions = cover_design_metadata.get("dimensions", {})
        dimensions_text = ""
        if dimensions:
            dimensions_text = f", {dimensions.get('width')}x{dimensions.get('height')} px"
        return f"{orientation}, {colors_text}, {transparency}{dimensions_text}"

