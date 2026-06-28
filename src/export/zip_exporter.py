from __future__ import annotations

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


class ZipExporter:
    def create_zip(self, output_path: Path, files: dict[Path, str]) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with ZipFile(output_path, "w", compression=ZIP_DEFLATED) as archive:
            for source_path, archive_name in files.items():
                if source_path.exists() and source_path.is_file():
                    archive.write(source_path, archive_name)
        return output_path

