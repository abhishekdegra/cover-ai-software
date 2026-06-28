from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING

from loguru import logger

from src.composer.composer import CoverComposer
from src.composer.composition_models import CompositionRequest, CompositionResult
from src.composer.cover_template import CoverTemplateBuilder
from src.composer.design_mapper import DesignMapper
from src.vision.models import PhoneSession

if TYPE_CHECKING:
    from src.mvp.models import CoverDesign


class CompositionService:
    def __init__(
        self,
        template_builder: CoverTemplateBuilder | None = None,
        design_mapper: DesignMapper | None = None,
        composer: CoverComposer | None = None,
    ) -> None:
        self.template_builder = template_builder or CoverTemplateBuilder()
        self.design_mapper = design_mapper or DesignMapper()
        self.composer = composer or CoverComposer()

    def build_request(
        self,
        phone_session: PhoneSession,
        cover_design: "CoverDesign",
        analysis_path: Path | None = None,
    ) -> CompositionRequest:
        analysis_file = analysis_path or phone_session.working_dir / "analysis.json"
        if not analysis_file.exists():
            raise ValueError(f"analysis.json is required before composition: {analysis_file}")

        analysis = json.loads(analysis_file.read_text(encoding="utf-8"))
        if not isinstance(analysis, dict):
            raise ValueError("analysis.json must contain a JSON object.")

        return CompositionRequest(
            session_id=phone_session.session_id,
            phone_reference_paths=[stored.processed_path for stored in phone_session.images.values()],
            cover_design=cover_design,
            analysis_path=analysis_file,
            analysis=analysis,
            composition_dir=phone_session.working_dir / "composition",
        )

    def compose(self, request: CompositionRequest) -> CompositionResult:
        self.design_mapper.validate_resolution(request.cover_design)
        request.composition_dir.mkdir(parents=True, exist_ok=True)

        template = self.template_builder.build(request.analysis)
        design_file, normalized_design_file, design_dimensions = self.design_mapper.prepare_design_files(
            request.cover_design,
            request.composition_dir,
        )
        design_payload = self.design_mapper.build_mapping_payload(
            template,
            normalized_design_file,
            design_dimensions,
        )

        provider_payload_file = request.composition_dir / "provider_payload.json"
        composition_file = request.composition_dir / "composition.json"
        provider_payload = self.composer.build_provider_payload(request, template, design_payload)
        self.composer.save_json(provider_payload_file, provider_payload)

        result = CompositionResult(
            session_id=request.session_id,
            composition_dir=request.composition_dir,
            composition_file=composition_file,
            design_file=design_file,
            normalized_design_file=normalized_design_file,
            provider_payload_file=provider_payload_file,
            template=template,
            design_dimensions=design_dimensions,
            ready_for_ai_provider=True,
            created_at=datetime.now(timezone.utc),
            metadata={
                "analysis_file": str(request.analysis_path),
                "phone_reference_count": len(request.phone_reference_paths),
            },
        )
        self.composer.save_json(composition_file, self.composer.composition_payload(result))
        logger.info(f"Prepared cover composition for session {request.session_id}: {composition_file}")
        return result
