from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

import cv2
import numpy as np
from PIL import Image, ImageStat


class VisionAnalyzer:
    def analyze(self, image_path: Path) -> Dict[str, Any]:
        with Image.open(image_path) as image:
            rgb = image.convert("RGB")
            width, height = rgb.size
            stat = ImageStat.Stat(rgb)
            mean_rgb = [round(value, 2) for value in stat.mean]

        bgr = cv2.imread(str(image_path))
        if bgr is None:
            raise ValueError(f"OpenCV could not read processed image: {image_path}")

        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        blur = cv2.GaussianBlur(gray, (5, 5), 0)
        edges = cv2.Canny(blur, 40, 120)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        bounding_box = None
        phone_coverage = 0.0
        if contours:
            contour = max(contours, key=cv2.contourArea)
            x, y, w, h = cv2.boundingRect(contour)
            image_area = max(width * height, 1)
            contour_area = cv2.contourArea(contour)
            phone_coverage = round(float(contour_area / image_area), 4)
            bounding_box = {
                "x": int(x),
                "y": int(y),
                "width": int(w),
                "height": int(h),
                "normalized": {
                    "x": round(x / width, 4),
                    "y": round(y / height, 4),
                    "width": round(w / width, 4),
                    "height": round(h / height, 4),
                },
            }

        brightness = round(float(np.mean(gray)), 2)
        contrast = round(float(np.std(gray)), 2)
        sharpness = round(float(cv2.Laplacian(gray, cv2.CV_64F).var()), 2)
        edge_density = round(float(np.count_nonzero(edges) / edges.size), 4)

        return {
            "dimensions": {"width": width, "height": height},
            "orientation": "portrait" if height >= width else "landscape",
            "aspect_ratio": round(width / height, 4) if height else 0,
            "mean_rgb": mean_rgb,
            "brightness": brightness,
            "contrast": contrast,
            "sharpness": sharpness,
            "edge_density": edge_density,
            "detected_phone_bounds": bounding_box,
            "phone_coverage_estimate": phone_coverage,
        }

