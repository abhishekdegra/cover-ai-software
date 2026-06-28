from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

from src.vision.models import PhoneSession, PhoneView, VisionResult


class SessionManager:
    def __init__(self, sessions_root: Path) -> None:
        self.sessions_root = sessions_root

    def create_session(self) -> PhoneSession:
        session = PhoneSession()
        session.working_dir = self.sessions_root / session.session_id
        session.thumbnail_dir = session.working_dir / "thumbnails"
        session.processed_dir = session.working_dir / "processed"
        session.metadata_file = session.working_dir / "metadata.json"

        for directory in (
            session.working_dir,
            session.thumbnail_dir,
            session.processed_dir,
            session.working_dir / "source",
        ):
            directory.mkdir(parents=True, exist_ok=True)

        return session

    def persist_metadata(self, session: PhoneSession) -> None:
        payload = self._metadata_payload(session)
        session.metadata_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def _metadata_payload(self, session: PhoneSession) -> dict[str, Any]:
        return {
            "session_id": session.session_id,
            "created_at": session.created_at.isoformat(),
            "working_dir": str(session.working_dir),
            "metadata_file": str(session.metadata_file),
            "thumbnail_cache": str(session.thumbnail_dir),
            "required_views": [view.value for view in PhoneView],
            "required_back_image_present": session.has_required_back_image,
            "uploaded_views": session.uploaded_views,
            "is_ready_for_future_rendering": session.has_required_back_image,
            "images": {
                view.value: self._json_safe(stored_image)
                for view, stored_image in session.images.items()
            },
            "analysis": {
                view.value: analysis
                for view, analysis in session.analysis.items()
            },
        }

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

