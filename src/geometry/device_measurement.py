from __future__ import annotations

import cv2
import numpy as np

from src.geometry.edge_detector import LoadedImage
from src.geometry.geometry_models import BoundingBox, Detection


class DeviceMeasurement:
    def estimate_dimensions(self, outline: Detection, image: LoadedImage) -> Detection:
        height, width = image.gray.shape
        if not outline.box:
            return Detection(detected=False, confidence=0.0)

        return Detection(
            detected=True,
            confidence=outline.confidence,
            box=outline.box,
            metadata={
                "width_px": int(outline.box.width * width),
                "height_px": int(outline.box.height * height),
            },
        )

    def estimate_thickness(self, side_images: list[LoadedImage]) -> Detection:
        if not side_images:
            return Detection(detected=False, confidence=0.0)

        estimates = []
        for image in side_images:
            contours, _ = cv2.findContours(image.edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if not contours:
                continue
            contour = max(contours, key=cv2.contourArea)
            x, y, w, h = cv2.boundingRect(contour)
            thickness_px = min(w, h)
            long_edge_px = max(w, h)
            estimates.append((thickness_px, long_edge_px))

        if not estimates:
            return Detection(detected=False, confidence=0.0)

        avg_thickness = sum(item[0] for item in estimates) / len(estimates)
        avg_long_edge = sum(item[1] for item in estimates) / len(estimates)
        confidence = min(1.0, 0.35 + len(estimates) * 0.25)
        return Detection(
            detected=True,
            confidence=round(confidence, 4),
            metadata={
                "thickness_px": round(avg_thickness, 2),
                "long_edge_px": round(avg_long_edge, 2),
                "source_views": len(estimates),
            },
        )

    def detect_speaker_area(self, bottom_image: LoadedImage | None) -> Detection:
        if bottom_image is None:
            return Detection(detected=False, confidence=0.0)

        height, width = bottom_image.gray.shape
        roi_y = int(height * 0.35)
        roi = bottom_image.edges[roi_y:, :]
        vertical_projection = np.count_nonzero(roi, axis=0)
        active_columns = np.where(vertical_projection > max(1, roi.shape[0] * 0.08))[0]
        if active_columns.size == 0:
            return Detection(detected=False, confidence=0.0)

        x1, x2 = int(active_columns.min()), int(active_columns.max())
        confidence = min(1.0, 0.3 + active_columns.size / max(width, 1))
        return Detection(
            detected=True,
            confidence=round(confidence, 4),
            box=BoundingBox(
                x=round(x1 / width, 4),
                y=round(roi_y / height, 4),
                width=round((x2 - x1 + 1) / width, 4),
                height=round((height - roi_y) / height, 4),
            ),
            metadata={"active_columns": int(active_columns.size)},
        )

    def detect_charging_port_area(self, bottom_image: LoadedImage | None) -> Detection:
        if bottom_image is None:
            return Detection(detected=False, confidence=0.0)

        height, width = bottom_image.gray.shape
        roi_y = int(height * 0.35)
        roi = bottom_image.edges[roi_y:, :]
        contours, _ = cv2.findContours(roi, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        center_x = width / 2
        candidates = []
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            if w > h and width * 0.03 <= w <= width * 0.35:
                candidates.append((abs((x + w / 2) - center_x), x, y + roi_y, w, h))

        if not candidates:
            return Detection(detected=False, confidence=0.0)

        _, x, y, w, h = min(candidates, key=lambda item: item[0])
        confidence = min(1.0, 0.45 + (1 - abs((x + w / 2) - center_x) / max(center_x, 1)) * 0.4)
        return Detection(
            detected=True,
            confidence=round(confidence, 4),
            box=BoundingBox(
                x=round(x / width, 4),
                y=round(y / height, 4),
                width=round(w / width, 4),
                height=round(h / height, 4),
            ),
        )

    def detect_side_button_regions(self, side_images: list[LoadedImage]) -> list[Detection]:
        detections: list[Detection] = []
        for image in side_images:
            height, width = image.gray.shape
            contours, _ = cv2.findContours(image.edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for contour in contours:
                x, y, w, h = cv2.boundingRect(contour)
                if h > w * 2 and 0.03 <= h / height <= 0.35 and w / width <= 0.25:
                    detections.append(
                        Detection(
                            detected=True,
                            confidence=0.55,
                            box=BoundingBox(
                                x=round(x / width, 4),
                                y=round(y / height, 4),
                                width=round(w / width, 4),
                                height=round(h / height, 4),
                            ),
                            metadata={"source_path": str(image.path)},
                        )
                    )
        return detections[:6]

