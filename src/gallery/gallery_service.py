from __future__ import annotations

from PIL import Image

from src.gallery.gallery_models import Gallery, GalleryImage
from src.mvp.models import GenerationSession


class GalleryService:
    def build_gallery(self, session: GenerationSession) -> Gallery:
        preview = self._preview_image(session)
        images: list[GalleryImage] = []

        if session.generation_result is not None:
            for generated in session.generation_result.images:
                images.append(
                    GalleryImage(
                        image_id=generated.image_id,
                        file_path=generated.file_path,
                        image_type="generated",
                        title=generated.shot_type,
                        provider=generated.provider,
                        model=generated.model,
                        dimensions=generated.dimensions,
                        metadata={
                            **generated.metadata,
                            "prompt": generated.prompt,
                            "status": generated.status.value
                            if hasattr(generated.status, "value")
                            else str(generated.status),
                        },
                    )
                )

        return Gallery(session_id=session.session_id, preview=preview, images=images)

    def _preview_image(self, session: GenerationSession) -> GalleryImage | None:
        if session.preview is None or not session.preview.preview_file.exists():
            return None
        return GalleryImage(
            image_id=session.preview.preview_id,
            file_path=session.preview.preview_file,
            image_type="preview",
            title="Approved Preview" if session.preview.approved else "Preview",
            provider=session.preview.provider,
            model=session.preview.model,
            dimensions=self._image_dimensions(session.preview.preview_file),
            metadata={
                **session.preview.metadata,
                "status": session.preview.status.value
                if hasattr(session.preview.status, "value")
                else str(session.preview.status),
                "approved": session.preview.approved,
            },
        )

    def _image_dimensions(self, image_path) -> tuple[int, int] | None:
        try:
            with Image.open(image_path) as image:
                return image.size
        except OSError:
            return None

