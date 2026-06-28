from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np


@dataclass(frozen=True)
class LoadedImage:
    path: Path
    bgr: np.ndarray
    gray: np.ndarray
    edges: np.ndarray


class EdgeDetector:
    def __init__(self, low_threshold: int = 40, high_threshold: int = 130) -> None:
        self.low_threshold = low_threshold
        self.high_threshold = high_threshold

    def load_normalized_image(self, image_path: Path) -> LoadedImage:
        bgr = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
        if bgr is None:
            raise ValueError(f"Could not load normalized image: {image_path}")

        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        blur = cv2.GaussianBlur(gray, (5, 5), 0)
        edges = cv2.Canny(blur, self.low_threshold, self.high_threshold)
        return LoadedImage(path=image_path, bgr=bgr, gray=gray, edges=edges)

