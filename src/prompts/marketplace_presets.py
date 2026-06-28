from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MarketplacePreset:
    name: str
    goal: str
    background: str
    framing: str
    quality_bar: str


MARKETPLACE_PRESETS: dict[str, MarketplacePreset] = {
    "Meesho": MarketplacePreset(
        name="Meesho",
        goal="clear catalog image optimized for value-commerce marketplace browsing",
        background="clean light background with simple practical styling",
        framing="phone cover centered and easy to inspect on mobile screens",
        quality_bar="sharp, bright, realistic, trustworthy seller listing quality",
    ),
    "Flipkart": MarketplacePreset(
        name="Flipkart",
        goal="polished Indian ecommerce product image with strong visual clarity",
        background="clean marketplace background with mild depth and subtle shadows",
        framing="balanced product-first framing with visible case edges and camera cutout",
        quality_bar="high detail, realistic material, crisp design reproduction",
    ),
    "Amazon": MarketplacePreset(
        name="Amazon",
        goal="premium marketplace-ready product photography",
        background="pure or near-white compliant ecommerce background",
        framing="centered product composition with full device visible",
        quality_bar="ultra realistic, sharp focus, no distractions, commercial catalog quality",
    ),
    "Shopify": MarketplacePreset(
        name="Shopify",
        goal="brand-store product imagery suitable for direct-to-consumer landing pages",
        background="tasteful lifestyle or studio background aligned with the product style",
        framing="editorial but product-faithful framing with clear design visibility",
        quality_bar="premium brand photography, refined shadows, realistic phone case finish",
    ),
}


def get_marketplace_preset(name: str) -> MarketplacePreset:
    try:
        return MARKETPLACE_PRESETS[name]
    except KeyError as exc:
        supported = ", ".join(MARKETPLACE_PRESETS)
        raise ValueError(f"Unsupported marketplace preset '{name}'. Supported presets: {supported}.") from exc

