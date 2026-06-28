from __future__ import annotations

import cv2
import numpy as np

from src.geometry.edge_detector import LoadedImage
from src.geometry.geometry_models import Detection, Point


class CornerDetector:
    def detect(self, contour: np.ndarray | None, image: LoadedImage) -> Detection:
        if contour is None:
            return Detection(detected=False, confidence=0.0)

        height, width = image.gray.shape
        x, y, w, h = cv2.boundingRect(contour)
        corner_size = max(6, int(min(w, h) * 0.16))
        corner_regions = [
            image.edges[y : y + corner_size, x : x + corner_size],
            image.edges[y : y + corner_size, x + w - corner_size : x + w],
            image.edges[y + h - corner_size : y + h, x : x + corner_size],
            image.edges[y + h - corner_size : y + h, x + w - corner_size : x + w],
        ]
        densities = [
            float(np.count_nonzero(region) / max(region.size, 1))
            for region in corner_regions
        ]
        average_density = sum(densities) / len(densities)
        confidence = min(1.0, average_density * 8)

        return Detection(
            detected=confidence >= 0.2,
            confidence=round(confidence, 4),
            points=[
                Point(round(x / width, 4), round(y / height, 4)),
                Point(round((x + w) / width, 4), round(y / height, 4)),
                Point(round(x / width, 4), round((y + h) / height, 4)),
                Point(round((x + w) / width, 4), round((y + h) / height, 4)),
            ],
            metadata={
                "corner_edge_density": round(average_density, 4),
                "estimated_radius_px": int(corner_size / 2),
            },
        )

