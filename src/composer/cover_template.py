from __future__ import annotations

from typing import Any

from src.composer.composition_models import CoverTemplate


class CoverTemplateBuilder:
    def build(self, analysis: dict[str, Any]) -> CoverTemplate:
        phone = analysis.get("phone", {})
        recommendations = analysis.get("recommendations", {})
        case_type = phone.get("estimated_case_type") or "standard protective case"
        camera_cutout = recommendations.get("best_camera_cutout") or self._camera_cutout_from_phone(phone)

        return CoverTemplate(
            case_type=case_type,
            camera_cutout=camera_cutout,
            placement_notes=recommendations.get("placement_notes") or "Center the artwork on the back case surface.",
            safe_area={
                "x": 0.08,
                "y": 0.12,
                "width": 0.84,
                "height": 0.78,
            },
            provider_notes=recommendations.get("rendering_notes")
            or "Preserve the uploaded design and compose it realistically onto the phone cover.",
        )

    def _camera_cutout_from_phone(self, phone: dict[str, Any]) -> str:
        position = phone.get("camera_position") or "top left"
        layout = phone.get("camera_layout") or "camera island"
        return f"{position} {layout} cutout"
