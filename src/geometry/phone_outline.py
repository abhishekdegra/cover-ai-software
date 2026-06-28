from __future__ import annotations

import cv2
import numpy as np

from src.geometry.edge_detector import LoadedImage
from src.geometry.geometry_models import BoundingBox, Detection, Point


class PhoneOutlineDetector:
    def detect_phone_contour(self, image: LoadedImage) -> tuple[np.ndarray | None, Detection]:
        height, width = image.gray.shape
        image_area = max(width * height, 1)

        contours, _ = cv2.findContours(image.edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        contour = self._largest_contour(contours)

        if contour is None or cv2.contourArea(contour) < image_area * 0.02:
            contour = self._threshold_contour(image.gray)

        if contour is None:
            return None, Detection(detected=False, confidence=0.0)

        x, y, w, h = cv2.boundingRect(contour)
        area_ratio = cv2.contourArea(contour) / image_area
        rectangularity = cv2.contourArea(contour) / max(w * h, 1)
        confidence = min(1.0, max(0.0, (area_ratio * 1.4 + rectangularity) / 2))

        box = BoundingBox(
            x=round(x / width, 4),
            y=round(y / height, 4),
            width=round(w / width, 4),
            height=round(h / height, 4),
        )
        points = self._normalized_polygon(contour, width, height)
        return contour, Detection(
            detected=True,
            confidence=round(confidence, 4),
            box=box,
            points=points,
            metadata={"area_ratio": round(area_ratio, 4), "rectangularity": round(rectangularity, 4)},
        )

    def detect_device_outline(self, contour: np.ndarray | None, image: LoadedImage) -> Detection:
        if contour is None:
            return Detection(detected=False, confidence=0.0)

        height, width = image.gray.shape
        epsilon = 0.018 * cv2.arcLength(contour, True)
        polygon = cv2.approxPolyDP(contour, epsilon, True)
        hull = cv2.convexHull(polygon)
        points = self._normalized_polygon(hull, width, height)
        confidence = min(1.0, 0.45 + (len(points) / 12))
        x, y, w, h = cv2.boundingRect(hull)

        return Detection(
            detected=len(points) >= 4,
            confidence=round(confidence, 4),
            box=BoundingBox(
                x=round(x / width, 4),
                y=round(y / height, 4),
                width=round(w / width, 4),
                height=round(h / height, 4),
            ),
            points=points,
            metadata={"polygon_points": len(points)},
        )

    def _largest_contour(self, contours: tuple[np.ndarray, ...]) -> np.ndarray | None:
        if not contours:
            return None
        return max(contours, key=cv2.contourArea)

    def _threshold_contour(self, gray: np.ndarray) -> np.ndarray | None:
        _, threshold = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        contours, _ = cv2.findContours(threshold, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        return self._largest_contour(contours)

    def _normalized_polygon(self, contour: np.ndarray, width: int, height: int) -> list[Point]:
        points = contour.reshape(-1, 2)
        return [
            Point(x=round(float(x) / width, 4), y=round(float(y) / height, 4))
            for x, y in points[:24]
        ]

