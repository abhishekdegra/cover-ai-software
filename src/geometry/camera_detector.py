from __future__ import annotations

import cv2
import numpy as np

from src.geometry.edge_detector import LoadedImage
from src.geometry.geometry_models import BoundingBox, Detection


class CameraDetector:
    def detect_camera_island(self, image: LoadedImage) -> Detection:
        height, width = image.gray.shape
        search = image.gray[: int(height * 0.45), :]
        circles = cv2.HoughCircles(
            search,
            cv2.HOUGH_GRADIENT,
            dp=1.2,
            minDist=max(20, int(width * 0.08)),
            param1=80,
            param2=18,
            minRadius=max(4, int(width * 0.015)),
            maxRadius=max(8, int(width * 0.12)),
        )
        if circles is None:
            return Detection(detected=False, confidence=0.0)

        circle = sorted(np.round(circles[0, :]).astype(int), key=lambda item: item[2], reverse=True)[0]
        cx, cy, radius = [int(value) for value in circle]
        confidence = min(1.0, 0.45 + radius / max(width, 1))
        return Detection(
            detected=True,
            confidence=round(confidence, 4),
            box=BoundingBox(
                x=round((cx - radius) / width, 4),
                y=round((cy - radius) / height, 4),
                width=round((radius * 2) / width, 4),
                height=round((radius * 2) / height, 4),
            ),
            metadata={"center": {"x": round(cx / width, 4), "y": round(cy / height, 4)}, "radius_px": radius},
        )

    def detect_flash_position(self, image: LoadedImage, camera: Detection) -> Detection:
        height, width = image.gray.shape
        search_height = int(height * 0.5)
        search = image.gray[:search_height, :]
        _, bright = cv2.threshold(search, 220, 255, cv2.THRESH_BINARY)
        contours, _ = cv2.findContours(bright, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        candidates = []
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            area = w * h
            if 8 <= area <= width * height * 0.02:
                candidates.append((x, y, w, h, area))

        if not candidates:
            return Detection(detected=False, confidence=0.0)

        x, y, w, h, area = max(candidates, key=lambda item: item[4])
        confidence = min(1.0, 0.35 + area / max(width * search_height * 0.01, 1))
        return Detection(
            detected=True,
            confidence=round(confidence, 4),
            box=BoundingBox(
                x=round(x / width, 4),
                y=round(y / height, 4),
                width=round(w / width, 4),
                height=round(h / height, 4),
            ),
            metadata={"near_camera": bool(camera.detected)},
        )

