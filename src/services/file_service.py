from pathlib import Path
from typing import List

import cv2
from PIL import Image


class FileService:
    IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"}

    @staticmethod
    def ensure_directories(paths: List[Path]) -> None:
        for path in paths:
            path.mkdir(parents=True, exist_ok=True)

    @classmethod
    def is_supported_image(cls, path: Path) -> bool:
        return path.suffix.lower() in cls.IMAGE_EXTENSIONS

    @classmethod
    def validate_image_file(cls, path: Path) -> bool:
        if not cls.is_supported_image(path):
            return False
        if not path.exists() or not path.is_file():
            return False

        try:
            with Image.open(path) as image:
                image.verify()
        except Exception:
            return False

        image_data = cv2.imread(str(path))
        return image_data is not None
