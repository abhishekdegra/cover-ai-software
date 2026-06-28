from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from loguru import logger

from config import settings
from src.ai.provider import AiProviderError, AiProviderProtocol
from src.ai.provider_factory import ProviderFactory
from src.ai.providers.mock_provider import MockProvider
from src.composer.composition_service import CompositionService
from src.export.export_service import ExportService
from src.gallery.gallery_models import Gallery
from src.gallery.gallery_service import GalleryService
from src.generation.generation_service import GenerationService
from src.generation.generation_models import GenerationRequest as MarketplaceGenerationRequest
from src.mvp.assets import MvpAssetService
from src.mvp.manifest import ManifestService
from src.mvp.models import DEFAULT_MARKETPLACE_SHOT_TYPES, AnalysisResult, GenerationRequest, GenerationSession
from src.preview.preview_service import PreviewService
from src.vision.engine import PhoneVisionEngine
from src.vision.models import PhoneView


class MvpWorkflow:
    MIN_PHONE_REFERENCES = 3

    def __init__(
        self,
        vision_engine: PhoneVisionEngine,
        provider: AiProviderProtocol | None = None,
        asset_service: MvpAssetService | None = None,
        manifest_service: ManifestService | None = None,
        composition_service: CompositionService | None = None,
        preview_service: PreviewService | None = None,
        generation_service: GenerationService | None = None,
        gallery_service: GalleryService | None = None,
        export_service: ExportService | None = None,
        output_root: Path | None = None,
    ) -> None:
        self.vision_engine = vision_engine
        self.provider = provider or ProviderFactory.create_provider()
        self.asset_service = asset_service or MvpAssetService()
        self.manifest_service = manifest_service or ManifestService()
        self.composition_service = composition_service or CompositionService()
        self.preview_service = preview_service or PreviewService(self.provider)
        self.generation_service = generation_service or GenerationService(self.provider)
        self.gallery_service = gallery_service or GalleryService()
        self.export_service = export_service or ExportService()
        self.output_root = output_root or settings.OUTPUT_DIR

    def create_session(self) -> GenerationSession:
        phone_session = self.vision_engine.create_session()
        output_dir = self.output_root / phone_session.session_id
        output_dir.mkdir(parents=True, exist_ok=True)
        session = GenerationSession(
            phone_session=phone_session,
            output_dir=output_dir,
            session_id=phone_session.session_id,
        )
        self.manifest_service.save_manifest(session)
        logger.info(f"Created MVP generation session: {session.session_id}")
        return session

    def create_session_from_phone_session(self, phone_session) -> GenerationSession:
        output_dir = self.output_root / phone_session.session_id
        output_dir.mkdir(parents=True, exist_ok=True)
        session = GenerationSession(
            phone_session=phone_session,
            output_dir=output_dir,
            session_id=phone_session.session_id,
        )
        self.manifest_service.save_manifest(session)
        logger.info(f"Adopted existing phone session for MVP workflow: {session.session_id}")
        return session

    def load_phone_images(self, session: GenerationSession, image_paths: list[Path]) -> None:
        if len(image_paths) < self.MIN_PHONE_REFERENCES:
            raise ValueError("At least 3 phone reference images are required.")
        if len(image_paths) > len(PhoneView):
            raise ValueError("At most 5 phone reference images are supported.")

        for view, image_path in zip(PhoneView, image_paths):
            self.vision_engine.process_upload(session.phone_session, view, image_path)

        session.touch()
        self.manifest_service.save_manifest(session)

    def load_cover_design(self, session: GenerationSession, design_path: Path) -> None:
        session.cover_design = self.asset_service.load_cover_design(design_path, session.phone_session.working_dir)
        session.touch()
        self.manifest_service.save_manifest(session)

    def build_generation_request(
        self,
        session: GenerationSession,
        prompt: str | None = None,
        target_count: int | None = None,
    ) -> GenerationRequest:
        if len(session.phone_session.images) < self.MIN_PHONE_REFERENCES:
            raise ValueError("At least 3 phone reference images are required before generation.")
        if session.cover_design is None:
            raise ValueError("A cover design is required before generation.")

        count = target_count or settings.AI_OUTPUT_COUNT
        request = GenerationRequest(
            session_id=session.session_id,
            phone_reference_paths=[stored.processed_path for stored in session.phone_session.images.values()],
            cover_design=session.cover_design,
            target_count=count,
            shot_types=DEFAULT_MARKETPLACE_SHOT_TYPES,
            prompt=prompt or self._default_prompt(),
            provider=self.provider.config.provider_name,
            preview_model=self.provider.config.preview_model,
            final_model=self.provider.config.final_model,
            output_dir=session.output_dir,
            session_working_dir=session.phone_session.working_dir,
            created_at=datetime.now(timezone.utc),
            metadata={"feature": "mvp_foundation"},
        )
        session.generation_request = request
        session.touch()
        self.manifest_service.save_manifest(session)
        return request

    def analyze_phone_with_provider(self, session: GenerationSession, prompt: str | None = None) -> Path:
        if session.cover_design is None and isinstance(self.provider, MockProvider):
            session.phone_analysis = self._analyze_phone_with_mock_without_design(session)
            session.touch()
            manifest_path = self.manifest_service.save_manifest(session)
            logger.info(f"Mock phone-only analysis completed for MVP session {session.session_id}")
            return manifest_path

        request = self.build_generation_request(session, prompt=prompt)
        try:
            session.phone_analysis = self.provider.analyze_phone_references(request)
        except AiProviderError as exc:
            self.manifest_service.save_manifest(session, errors=[str(exc)])
            logger.warning(f"Phone analysis failed for MVP session {session.session_id}: {exc}")
            raise
        except Exception as exc:
            message = f"Unexpected phone analysis error: {exc}"
            self.manifest_service.save_manifest(session, errors=[message])
            logger.exception(message)
            raise AiProviderError(message) from exc

        session.touch()
        manifest_path = self.manifest_service.save_manifest(session)
        logger.info(f"Phone analysis completed for MVP session {session.session_id}")
        return manifest_path

    def _analyze_phone_with_mock_without_design(self, session: GenerationSession) -> AnalysisResult:
        if len(session.phone_session.images) < self.MIN_PHONE_REFERENCES:
            raise ValueError("At least 3 phone reference images are required before analysis.")

        analysis = {
            "phone": {
                "brand": "unknown",
                "model": "unknown",
                "color": "unknown",
                "camera_layout": "unknown",
                "camera_position": "unknown",
                "estimated_case_type": "standard protective case",
            },
            "design": {
                "orientation": "",
                "dominant_colors": [],
                "transparent_background": False,
            },
            "recommendations": {
                "best_camera_cutout": "Use uploaded phone references for camera cutout planning.",
                "placement_notes": "Await cover design upload before final placement.",
                "rendering_notes": "Mock analysis only; no AI vision was used.",
            },
        }
        analysis_path = session.phone_session.working_dir / "analysis.json"
        analysis_path.write_text(json.dumps(analysis, indent=2), encoding="utf-8")

        return AnalysisResult(
            provider=self.provider.config.provider_name,
            model=self.provider.config.preview_model,
            reference_count=len(session.phone_session.images),
            analysis=analysis,
            analysis_path=analysis_path,
            summary="Mock phone-only analysis completed.",
            confidence=1.0,
            created_at=datetime.now(timezone.utc),
            metadata={"analysis_file": str(analysis_path), "cover_design_included": False},
        )

    def compose_cover(self, session: GenerationSession) -> Path:
        if session.cover_design is None:
            raise ValueError("A cover design is required before composition.")
        if session.phone_analysis is None:
            raise ValueError("Phone analysis is required before composition.")

        analysis_path = session.phone_analysis.analysis_path or session.phone_session.working_dir / "analysis.json"
        request = self.composition_service.build_request(
            phone_session=session.phone_session,
            cover_design=session.cover_design,
            analysis_path=analysis_path,
        )
        session.composition = self.composition_service.compose(request)
        session.touch()
        manifest_path = self.manifest_service.save_manifest(session)
        logger.info(f"Cover composition completed for MVP session {session.session_id}")
        return manifest_path

    def generate_preview_with_mock(self, session: GenerationSession, prompt: str | None = None) -> Path:
        self.generate_preview(session, prompt=prompt)
        return self.manifest_service.save_manifest(session)

    def generate_preview(self, session: GenerationSession, prompt: str | None = None) -> Path:
        if session.composition is None:
            raise ValueError("Cover composition is required before preview generation.")
        request = self.build_generation_request(session, prompt=prompt)
        preview_request = self.preview_service.build_request(request, session.composition, prompt=prompt)
        session.preview = self.preview_service.generate_preview(preview_request)
        session.touch()
        manifest_path = self.manifest_service.save_manifest(session)
        logger.info(f"Preview generated for MVP session {session.session_id}: {session.preview.preview_file}")
        return manifest_path

    def approve_preview(self, session: GenerationSession) -> Path:
        if session.preview is None:
            raise ValueError("A preview is required before approval.")
        session.preview = self.preview_service.approve_preview(session.preview)
        session.touch()
        manifest_path = self.manifest_service.save_manifest(session)
        logger.info(f"Preview approved for MVP session {session.session_id}: {session.preview.preview_file}")
        return manifest_path

    def build_marketplace_generation_request(
        self,
        session: GenerationSession,
        marketplace_preset: str = "Amazon",
        lighting_preset: str = "Studio White",
        camera_angle: str | None = None,
        background_preset: str | None = None,
    ) -> MarketplaceGenerationRequest:
        if session.phone_analysis is None or session.phone_analysis.analysis_path is None:
            raise ValueError("Phone analysis is required before marketplace generation.")
        if session.composition is None:
            raise ValueError("Cover composition is required before marketplace generation.")
        if session.preview is None or not session.preview.approved:
            raise ValueError("An approved preview is required before marketplace generation.")

        request = self.generation_service.build_request(
            session_id=session.session_id,
            analysis_path=session.phone_analysis.analysis_path,
            composition_file=session.composition.composition_file,
            cover_design_path=session.composition.normalized_design_file,
            approved_preview_path=session.preview.preview_file,
            output_dir=session.output_dir,
            prompt_dir=session.phone_session.working_dir / "prompts",
            marketplace_preset=marketplace_preset,
            lighting_preset=lighting_preset,
            camera_angle=camera_angle,
            background_preset=background_preset,
        )
        logger.info(f"Prompt intelligence completed for MVP session {session.session_id}: {request.prompt_file}")
        return request

    def generate_marketplace_images(self, session: GenerationSession) -> Path:
        request = self.build_marketplace_generation_request(session)
        session.generation_result = self.generation_service.generate(request)
        session.touch()
        manifest_path = self.manifest_service.save_manifest(session)
        logger.info(
            f"Generated {len(session.generation_result.images)} mock marketplace images for MVP session {session.session_id}"
        )
        return manifest_path

    def build_gallery(self, session: GenerationSession) -> Gallery:
        return self.gallery_service.build_gallery(session)

    def export_zip(self, session: GenerationSession) -> Path:
        zip_path = self.export_service.export_session_zip(session)
        logger.info(f"Exported session ZIP for MVP session {session.session_id}: {zip_path}")
        return zip_path

    def _default_prompt(self) -> str:
        return (
            "Create a realistic marketplace preview of the uploaded cover design applied to a phone case. "
            "Preserve the design faithfully. No real AI generation is performed by the mock provider."
        )
