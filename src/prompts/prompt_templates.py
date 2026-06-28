from __future__ import annotations

PROMPT_TEMPLATE = """Create an ultra realistic marketplace product photo of a phone cover.
Marketplace: {marketplace_name}
Marketplace goal: {marketplace_goal}
Shot type: {shot_type}
Camera angle: {camera_angle}
Lighting: {lighting}
Background: {background}
Phone: {phone_description}
Case type: {case_type}
Camera cutout: {camera_cutout}
Cover design: {design_description}
Placement: {placement_notes}
Rendering notes: {rendering_notes}
Composition: {composition_notes}
Preserve the uploaded cover design exactly. Keep the phone case physically realistic."""


PROVIDER_INSTRUCTIONS = [
    "Use the phone reference images for device shape, camera placement, color, and proportions.",
    "Use the normalized cover design as the only artwork source.",
    "Keep the camera cutout, side edges, and case material believable.",
    "Do not invent brand logos, extra text, or new artwork.",
]

