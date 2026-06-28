from __future__ import annotations

from pathlib import Path

from src.export.zip_exporter import ZipExporter
from src.mvp.models import GenerationSession


class ExportService:
    def __init__(self, zip_exporter: ZipExporter | None = None) -> None:
        self.zip_exporter = zip_exporter or ZipExporter()

    def export_session_zip(self, session: GenerationSession) -> Path:
        if session.generation_result is None:
            raise ValueError("Generated images are required before ZIP export.")

        output_path = session.output_dir / f"{session.session_id}_marketplace_images.zip"
        files = self._collect_files(session)
        if not files:
            raise ValueError("No exportable files were found for this session.")
        return self.zip_exporter.create_zip(output_path, files)

    def _collect_files(self, session: GenerationSession) -> dict[Path, str]:
        files: dict[Path, str] = {}

        if session.generation_result is not None:
            for generated in session.generation_result.images:
                files[generated.file_path] = f"images/{generated.file_path.name}"
            files[session.generation_result.manifest_file] = "generation_manifest.json"

        if session.preview is not None:
            files[session.preview.preview_json] = "preview.json"

        if session.phone_analysis is not None and session.phone_analysis.analysis_path is not None:
            files[session.phone_analysis.analysis_path] = "analysis.json"

        if session.composition is not None:
            files[session.composition.composition_file] = "composition.json"

        prompt_path = session.phone_session.working_dir / "prompts" / "prompt.json"
        files[prompt_path] = "prompt.json"

        return files

