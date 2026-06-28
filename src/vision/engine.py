from __future__ import annotations

from pathlib import Path

from loguru import logger

from src.vision.analyzer import VisionAnalyzer
from src.vision.image_processor import ImageProcessor
from src.vision.models import PhoneSession, PhoneView, VisionResult
from src.vision.session_manager import SessionManager


class PhoneVisionEngine:
    def __init__(
        self,
        sessions_root: Path,
        image_processor: ImageProcessor | None = None,
        analyzer: VisionAnalyzer | None = None,
        session_manager: SessionManager | None = None,
    ) -> None:
        self.session_manager = session_manager or SessionManager(sessions_root)
        self.image_processor = image_processor or ImageProcessor()
        self.analyzer = analyzer or VisionAnalyzer()

    def create_session(self) -> PhoneSession:
        session = self.session_manager.create_session()
        self.session_manager.persist_metadata(session)
        logger.info(f"Created phone vision session: {session.session_id}")
        return session

    def process_upload(self, session: PhoneSession, view: PhoneView, image_path: Path) -> VisionResult:
        stored_image = self.image_processor.process(
            source_path=image_path,
            view=view,
            processed_dir=session.processed_dir,
            thumbnail_dir=session.thumbnail_dir,
        )
        analysis = self.analyzer.analyze(stored_image.processed_path)

        session.images[view] = stored_image
        session.analysis[view] = analysis
        self.session_manager.persist_metadata(session)

        logger.info(f"Processed {view.value} image for phone vision session: {session.session_id}")
        return VisionResult(view=view, analysis=analysis, stored_image=stored_image)
