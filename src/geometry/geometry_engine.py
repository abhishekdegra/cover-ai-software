from __future__ import annotations

from loguru import logger

from src.geometry.camera_detector import CameraDetector
from src.geometry.corner_detector import CornerDetector
from src.geometry.device_measurement import DeviceMeasurement
from src.geometry.edge_detector import EdgeDetector, LoadedImage
from src.geometry.geometry_models import Detection, DeviceGeometry
from src.geometry.geometry_serializer import GeometrySerializer
from src.geometry.phone_outline import PhoneOutlineDetector
from src.vision.models import PhoneSession, PhoneView


class GeometryEngine:
    def __init__(
        self,
        edge_detector: EdgeDetector | None = None,
        outline_detector: PhoneOutlineDetector | None = None,
        corner_detector: CornerDetector | None = None,
        camera_detector: CameraDetector | None = None,
        measurement: DeviceMeasurement | None = None,
        serializer: GeometrySerializer | None = None,
    ) -> None:
        self.edge_detector = edge_detector or EdgeDetector()
        self.outline_detector = outline_detector or PhoneOutlineDetector()
        self.corner_detector = corner_detector or CornerDetector()
        self.camera_detector = camera_detector or CameraDetector()
        self.measurement = measurement or DeviceMeasurement()
        self.serializer = serializer or GeometrySerializer()

    def extract(self, session: PhoneSession) -> DeviceGeometry:
        if not session.images:
            raise ValueError("Geometry extraction requires at least one normalized phone image.")

        # 1. Load normalized images.
        images = self._load_session_images(session)
        primary_view = PhoneView.BACK if PhoneView.BACK in images else next(iter(images))
        primary_image = images[primary_view]

        # 2. Detect phone contour.
        contour, phone_contour = self.outline_detector.detect_phone_contour(primary_image)

        # 3. Detect device outline.
        device_outline = self.outline_detector.detect_device_outline(contour, primary_image)

        # 4. Detect rounded corners.
        corners = self.corner_detector.detect(contour, primary_image)

        # 5. Detect camera island.
        camera = self.camera_detector.detect_camera_island(primary_image)

        # 6. Detect flash position.
        flash = self.camera_detector.detect_flash_position(primary_image, camera)

        # 7. Estimate phone width and height in image space.
        estimated_dimensions = self.measurement.estimate_dimensions(phone_contour, primary_image)

        # 8. Estimate thickness when side images exist.
        side_images = [images[view] for view in (PhoneView.LEFT, PhoneView.RIGHT) if view in images]
        estimated_thickness = self.measurement.estimate_thickness(side_images)

        # 9. Detect speaker area when bottom image exists.
        bottom_image = images.get(PhoneView.BOTTOM)
        speaker = self.measurement.detect_speaker_area(bottom_image)

        # 10. Detect charging port area.
        charging_port = self.measurement.detect_charging_port_area(bottom_image)

        # 11. Detect side button regions.
        buttons = self.measurement.detect_side_button_regions(side_images)

        # 12. Produce a normalized device geometry object.
        geometry_file = session.working_dir / "geometry.json"
        confidence = self._overall_confidence(
            [device_outline, corners, camera, flash, estimated_dimensions, estimated_thickness, speaker, charging_port]
            + buttons
        )
        geometry = DeviceGeometry(
            session_id=session.session_id,
            device_outline=device_outline,
            camera=camera,
            flash=flash,
            buttons=buttons,
            speaker=speaker,
            charging_port=charging_port,
            corners=corners,
            estimated_dimensions=estimated_dimensions,
            estimated_thickness=estimated_thickness,
            confidence=confidence,
            geometry_file=str(geometry_file),
        )
        self.serializer.save(geometry, geometry_file)
        logger.info(f"Geometry extracted for phone session {session.session_id}: confidence={confidence}")
        return geometry

    def _load_session_images(self, session: PhoneSession) -> dict[PhoneView, LoadedImage]:
        loaded: dict[PhoneView, LoadedImage] = {}
        for view, stored_image in session.images.items():
            loaded[view] = self.edge_detector.load_normalized_image(stored_image.processed_path)
        return loaded

    def _overall_confidence(self, detections: list[Detection]) -> float:
        meaningful = [detection.confidence for detection in detections if detection.detected]
        if not meaningful:
            return 0.0
        required_weight = 0.45
        average = sum(meaningful) / len(meaningful)
        coverage_bonus = min(0.25, len(meaningful) * 0.025)
        return round(min(1.0, average * (1 - required_weight) + required_weight + coverage_bonus), 4)
