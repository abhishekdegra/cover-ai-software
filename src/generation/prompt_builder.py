from __future__ import annotations

from typing import Any

from src.generation.generation_models import SUPPORTED_SHOT_TYPES


class PromptBuilder:
    def build_prompts(
        self,
        analysis: dict[str, Any],
        composition: dict[str, Any],
        marketplace_style: str = "ultra realistic marketplace product photography",
        shot_types: list[str] | None = None,
    ) -> dict[str, str]:
        selected_shots = shot_types or SUPPORTED_SHOT_TYPES
        return {
            shot_type: self.build_prompt(analysis, composition, marketplace_style, shot_type)
            for shot_type in selected_shots
        }

    def build_prompt(
        self,
        analysis: dict[str, Any],
        composition: dict[str, Any],
        marketplace_style: str,
        shot_type: str,
    ) -> str:
        phone = analysis.get("phone", {})
        design = analysis.get("design", {})
        recommendations = analysis.get("recommendations", {})
        template = composition.get("template", {})

        return (
            f"Marketplace style: {marketplace_style}.\n"
            f"Shot type: {shot_type}.\n"
            f"Phone: {phone.get('brand', '')} {phone.get('model', '')}, color {phone.get('color', '')}.\n"
            f"Camera layout: {phone.get('camera_layout', '')}; position: {phone.get('camera_position', '')}.\n"
            f"Case type: {template.get('case_type', phone.get('estimated_case_type', 'standard protective case'))}.\n"
            f"Camera cutout: {template.get('camera_cutout', recommendations.get('best_camera_cutout', ''))}.\n"
            f"Design orientation: {design.get('orientation', '')}; dominant colors: {', '.join(design.get('dominant_colors', []))}.\n"
            f"Placement notes: {recommendations.get('placement_notes', '')}.\n"
            f"Rendering notes: {recommendations.get('rendering_notes', '')}.\n"
            "Preserve the uploaded cover design faithfully. Do not invent new artwork. "
            "No text overlays, watermarks, logos, or UI elements."
        )
