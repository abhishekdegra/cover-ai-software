from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

from src.mvp.models import GenerationManifest, GenerationSession


class ManifestService:
    SCHEMA_VERSION = "generation_manifest_v1"

    def build_manifest(self, session: GenerationSession, errors: list[str] | None = None) -> GenerationManifest:
        provider = session.generation_request.provider if session.generation_request else "unassigned"
        phone_reference_paths = (
            session.generation_request.phone_reference_paths
            if session.generation_request
            else [stored.processed_path for stored in session.phone_session.images.values()]
        )
        return GenerationManifest(
            schema_version=self.SCHEMA_VERSION,
            session_id=session.session_id,
            phone_session_id=session.phone_session.session_id,
            provider=provider,
            phone_reference_paths=phone_reference_paths,
            cover_design=session.cover_design,
            phone_analysis=session.phone_analysis,
            composition=session.composition,
            preview=session.preview,
            generation_result=session.generation_result,
            marketplace_images=session.marketplace_images,
            output_dir=session.output_dir,
            created_at=session.created_at,
            updated_at=session.updated_at,
            errors=errors or [],
        )

    def save_manifest(self, session: GenerationSession, errors: list[str] | None = None) -> Path:
        session.output_dir.mkdir(parents=True, exist_ok=True)
        manifest = self.build_manifest(session, errors)
        manifest_path = session.output_dir / "manifest.json"
        manifest_path.write_text(json.dumps(self._json_safe(manifest), indent=2), encoding="utf-8")
        return manifest_path

    def _json_safe(self, value: Any) -> Any:
        if isinstance(value, Path):
            return str(value)
        if isinstance(value, datetime):
            return value.isoformat()
        if isinstance(value, Enum):
            return value.value
        if is_dataclass(value):
            return {key: self._json_safe(item) for key, item in asdict(value).items()}
        if isinstance(value, dict):
            return {self._json_safe(key): self._json_safe(item) for key, item in value.items()}
        if isinstance(value, (list, tuple)):
            return [self._json_safe(item) for item in value]
        return value
