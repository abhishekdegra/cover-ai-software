from pathlib import Path

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from config.settings import APP_NAME, WINDOW_HEIGHT, WINDOW_WIDTH
from src.ai.providers.mock_provider import MockProvider
from src.core.logger import logger
from src.geometry.geometry_engine import GeometryEngine
from src.models.app_state import AppState
from src.mvp.workflow import MvpWorkflow
from src.services.file_service import FileService
from src.widgets.image_list_widget import ImageListWidget
from src.vision.engine import PhoneVisionEngine
from src.vision.models import PhoneView


class MainWindow(QWidget):
    GEOMETRY_CONFIDENCE_THRESHOLD = 0.55

    def __init__(self, state: AppState, vision_engine: PhoneVisionEngine, geometry_engine: GeometryEngine):
        super().__init__()
        self.state = state
        self.vision_engine = vision_engine
        self.geometry_engine = geometry_engine
        self.mvp_workflow = MvpWorkflow(vision_engine, provider=MockProvider())
        self.setWindowTitle(APP_NAME)
        self.resize(QSize(WINDOW_WIDTH, WINDOW_HEIGHT))
        self.setMinimumSize(QSize(1000, 700))
        self.setObjectName("main_window")
        self.phone_view_buttons: dict[PhoneView, QPushButton] = {}
        self.phone_view_status_labels: dict[PhoneView, QLabel] = {}

        self._init_ui()
        self._create_phone_session()

    def _init_ui(self) -> None:
        self.setStyleSheet(self._style_sheet())

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(24, 24, 24, 24)
        root_layout.setSpacing(20)

        content_layout = QHBoxLayout()
        content_layout.setSpacing(20)

        content_layout.addWidget(self._build_left_panel(), 2)
        content_layout.addWidget(self._build_center_panel(), 3)
        content_layout.addWidget(self._build_right_panel(), 1)

        root_layout.addLayout(content_layout)
        root_layout.addWidget(self._build_bottom_panel())

    def _build_card(self, title: str, widget: QWidget) -> QFrame:
        card = QFrame()
        card.setObjectName("card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(20, 20, 20, 20)
        card_layout.setSpacing(16)

        header = QLabel(title)
        header.setObjectName("card_title")
        card_layout.addWidget(header)
        card_layout.addWidget(widget)
        return card

    def _build_left_panel(self) -> QWidget:
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(16)

        self.new_session_button = QPushButton("New Phone Session")
        self.new_session_button.clicked.connect(self._create_phone_session)
        self.new_session_button.setObjectName("secondary_button")
        layout.addWidget(self.new_session_button)

        for view in PhoneView:
            row = QHBoxLayout()
            button = QPushButton(f"Upload {view.label}")
            button.clicked.connect(lambda checked=False, selected_view=view: self._on_upload_phone_view(selected_view))
            button.setObjectName("primary_button" if view == PhoneView.BACK else "secondary_button")

            status_label = QLabel("Required" if view == PhoneView.BACK else "Optional")
            status_label.setObjectName("info_label")

            self.phone_view_buttons[view] = button
            self.phone_view_status_labels[view] = status_label
            row.addWidget(button, 2)
            row.addWidget(status_label, 1)
            layout.addLayout(row)

        self.image_list_widget = ImageListWidget()

        layout.addWidget(self.image_list_widget)
        return self._build_card("Phone Images", container)

    def _build_center_panel(self) -> QWidget:
        outer = QWidget()
        outer_layout = QVBoxLayout(outer)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(20)

        design_container = QWidget()
        layout = QVBoxLayout(design_container)
        layout.setSpacing(16)

        self.design_upload_button = QPushButton("Upload Design Image")
        self.design_upload_button.clicked.connect(self._on_upload_design_image)
        self.design_upload_button.setObjectName("secondary_button")

        self.design_preview_label = QLabel("No design uploaded")
        self.design_preview_label.setFixedSize(520, 420)
        self.design_preview_label.setAlignment(Qt.AlignCenter)
        self.design_preview_label.setObjectName("preview_label")

        layout.addWidget(self.design_upload_button)
        layout.addWidget(self.design_preview_label, alignment=Qt.AlignCenter)
        outer_layout.addWidget(self._build_card("Cover Design", design_container), 3)
        outer_layout.addWidget(self._build_card("Preview", self._build_preview_panel()), 3)
        outer_layout.addWidget(self._build_card("Gallery", self._build_gallery_panel()), 3)
        outer_layout.addWidget(self._build_card("Geometry Analysis", self._build_geometry_panel()), 2)
        return outer

    def _build_preview_panel(self) -> QWidget:
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(12)

        self.generated_preview_label = QLabel("No preview generated")
        self.generated_preview_label.setFixedSize(520, 280)
        self.generated_preview_label.setAlignment(Qt.AlignCenter)
        self.generated_preview_label.setObjectName("preview_label")

        self.preview_progress = QProgressBar()
        self.preview_progress.setRange(0, 100)
        self.preview_progress.setValue(0)
        self.preview_progress.setTextVisible(False)

        button_row = QHBoxLayout()
        self.generate_preview_button = QPushButton("Generate Preview")
        self.generate_preview_button.clicked.connect(self._on_generate_preview)
        self.generate_preview_button.setObjectName("primary_button")

        self.approve_preview_button = QPushButton("Approve Preview")
        self.approve_preview_button.clicked.connect(self._on_approve_preview)
        self.approve_preview_button.setObjectName("secondary_button")
        self.approve_preview_button.setEnabled(False)

        self.regenerate_preview_button = QPushButton("Regenerate Preview")
        self.regenerate_preview_button.clicked.connect(self._on_regenerate_preview)
        self.regenerate_preview_button.setObjectName("secondary_button")
        self.regenerate_preview_button.setEnabled(False)

        button_row.addWidget(self.generate_preview_button)
        button_row.addWidget(self.approve_preview_button)
        button_row.addWidget(self.regenerate_preview_button)

        self.preview_status_label = QLabel("Preview status: Pending")
        self.preview_status_label.setObjectName("info_label")

        layout.addWidget(self.generated_preview_label, alignment=Qt.AlignCenter)
        layout.addWidget(self.preview_progress)
        layout.addLayout(button_row)
        layout.addWidget(self.preview_status_label)
        return container

    def _build_gallery_panel(self) -> QWidget:
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(12)

        self.gallery_widget = ImageListWidget()
        self.gallery_widget.setMinimumHeight(180)

        self.gallery_metadata_label = QLabel("Gallery: No generated images")
        self.gallery_metadata_label.setWordWrap(True)
        self.gallery_metadata_label.setObjectName("info_label")

        self.download_zip_button = QPushButton("Download ZIP")
        self.download_zip_button.clicked.connect(self._on_download_zip)
        self.download_zip_button.setObjectName("secondary_button")
        self.download_zip_button.setEnabled(False)

        layout.addWidget(self.gallery_widget)
        layout.addWidget(self.gallery_metadata_label)
        layout.addWidget(self.download_zip_button)
        return container

    def _build_geometry_panel(self) -> QWidget:
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(12)

        self.geometry_analyze_button = QPushButton("Analyze Geometry")
        self.geometry_analyze_button.clicked.connect(self._on_analyze_geometry)
        self.geometry_analyze_button.setObjectName("primary_button")

        self.geometry_progress = QProgressBar()
        self.geometry_progress.setRange(0, 100)
        self.geometry_progress.setValue(0)
        self.geometry_progress.setTextVisible(False)

        self.outline_detected_label = QLabel("Outline detected: Pending")
        self.camera_detected_label = QLabel("Camera detected: Pending")
        self.flash_detected_label = QLabel("Flash detected: Pending")
        self.buttons_detected_label = QLabel("Buttons detected: Pending")
        self.thickness_estimated_label = QLabel("Thickness estimated: Pending")
        self.geometry_confidence_label = QLabel("Overall confidence: Pending")
        self.geometry_status_label = QLabel("Geometry status: Pending")

        layout.addWidget(self.geometry_analyze_button)
        layout.addWidget(self.geometry_progress)
        for widget in (
            self.outline_detected_label,
            self.camera_detected_label,
            self.flash_detected_label,
            self.buttons_detected_label,
            self.thickness_estimated_label,
            self.geometry_confidence_label,
            self.geometry_status_label,
        ):
            widget.setObjectName("info_label")
            layout.addWidget(widget)

        return container

    def _build_right_panel(self) -> QWidget:
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(16)

        self.phone_count_label = QLabel("Phone Images Count: 0")
        self.session_id_label = QLabel("Phone Session: Not created")
        self.session_ready_label = QLabel("Back Image Required: Missing")
        self.metadata_file_label = QLabel("Metadata File: Pending")
        self.design_status_label = QLabel("Design Uploaded: No")
        self.output_dir_label = QLabel(f"Output Folder: {self.state.output_dir}")
        self.status_label = QLabel("Application Status: Ready")

        for widget in (
            self.phone_count_label,
            self.session_id_label,
            self.session_ready_label,
            self.metadata_file_label,
            self.design_status_label,
            self.output_dir_label,
            self.status_label,
        ):
            widget.setObjectName("info_label")
            layout.addWidget(widget)

        layout.addStretch(1)
        return self._build_card("Project Information", container)

    def _build_bottom_panel(self) -> QWidget:
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)

        self.generate_button = QPushButton("Generate Marketplace Images")
        self.generate_button.setObjectName("generate_button")
        self.generate_button.clicked.connect(self._on_generate_marketplace_images)

        layout.addStretch(1)
        layout.addWidget(self.generate_button)
        layout.addStretch(1)
        return container

    def _create_phone_session(self) -> None:
        session = self.vision_engine.create_session()
        self.state.set_phone_session(session)
        self.image_list_widget.clear()

        for view, label in self.phone_view_status_labels.items():
            label.setText("Required" if view == PhoneView.BACK else "Optional")

        self._reset_geometry_status()
        self._reset_preview_status()
        self._reset_gallery_status()
        self.status_label.setText(f"Application Status: Phone session ready ({self._provider_status_message()})")
        self._refresh_project_info()

    def _on_upload_phone_view(self, view: PhoneView) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            f"Select {view.label} Phone Image",
            str(Path.home()),
            "Image Files (*.png *.jpg *.jpeg *.bmp *.gif *.webp)",
        )
        if not file_path:
            return

        if self.state.phone_session is None:
            self._create_phone_session()

        path = Path(file_path)
        try:
            result = self.vision_engine.process_upload(self.state.phone_session, view, path)
        except ValueError as exc:
            logger.warning(str(exc))
            QMessageBox.warning(
                self,
                "Invalid Phone Image",
                "The selected file could not be processed as a phone image.",
            )
            return

        self.state.add_phone_images([result.stored_image.processed_path])
        self.state.geometry = None
        self.state.generation_session = None
        self._refresh_phone_thumbnails()
        self._reset_geometry_status()
        self._reset_preview_status()
        self._reset_gallery_status()
        self.phone_view_status_labels[view].setText("Uploaded")
        self.status_label.setText(f"Application Status: {view.label} analyzed")
        logger.info(f"Phone {view.value} upload analyzed: {path}")
        self._refresh_project_info()

    def _on_upload_design_image(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Design Image",
            str(Path.home()),
            "Image Files (*.png *.jpg *.jpeg *.bmp *.gif *.webp)",
        )
        if not file_path:
            return

        path = Path(file_path)
        if not FileService.validate_image_file(path):
            logger.warning(f"Rejected invalid design image: {path}")
            QMessageBox.warning(
                self,
                "Invalid Design Image",
                "The selected file could not be loaded as an image.",
            )
            return

        pixmap = QPixmap(str(path))
        if pixmap.isNull():
            logger.warning(f"Failed to create preview for design image: {path}")
            QMessageBox.warning(
                self,
                "Preview Failed",
                "The selected image was valid, but a preview could not be created.",
            )
            return

        self.state.set_cover_image(path)
        self.state.generation_session = None
        self._reset_preview_status()
        self._reset_gallery_status()
        self.design_preview_label.setPixmap(
            pixmap.scaled(
                self.design_preview_label.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
        )
        self.status_label.setText("Application Status: Design ready")
        logger.info(f"Design image uploaded: {path}")
        self._refresh_project_info()

    def _on_generate_preview(self) -> None:
        self._run_preview_pipeline(regenerate=False)

    def _on_regenerate_preview(self) -> None:
        self._run_preview_pipeline(regenerate=True)

    def _on_approve_preview(self) -> None:
        try:
            generation_session = self._ensure_generation_session()
            self.mvp_workflow.approve_preview(generation_session)
        except ValueError as exc:
            QMessageBox.warning(self, "Preview Approval Failed", str(exc))
            return

        self.preview_status_label.setText("Preview status: Approved")
        self.status_label.setText("Application Status: Preview approved")
        self.approve_preview_button.setEnabled(False)
        self.regenerate_preview_button.setEnabled(True)

    def _run_preview_pipeline(self, regenerate: bool) -> None:
        if not self.state.phone_session or len(self.state.phone_session.images) < 3:
            QMessageBox.warning(self, "Phone Images Required", "Upload at least 3 phone images before preview.")
            return
        if not self.state.cover_image:
            QMessageBox.warning(self, "Cover Design Required", "Upload a cover design before preview.")
            return

        self._set_preview_controls_enabled(False)
        self.preview_progress.setRange(0, 0)
        self.preview_status_label.setText("Preview status: Generating")
        self.status_label.setText("Application Status: Preview generation running")
        QApplication.processEvents()

        try:
            generation_session = self._ensure_generation_session()
            if generation_session.cover_design is None:
                self.mvp_workflow.load_cover_design(generation_session, self.state.cover_image)
            if generation_session.phone_analysis is None:
                self.mvp_workflow.analyze_phone_with_provider(generation_session)
            if generation_session.composition is None:
                self.mvp_workflow.compose_cover(generation_session)
            self.mvp_workflow.generate_preview(generation_session)
            self._show_generated_preview(generation_session.preview.preview_file)
        except ValueError as exc:
            logger.warning(str(exc))
            QMessageBox.warning(self, "Preview Failed", str(exc))
            self.preview_status_label.setText("Preview status: Failed")
        finally:
            self.preview_progress.setRange(0, 100)
            self.preview_progress.setValue(100 if self.state.generation_session and self.state.generation_session.preview else 0)
            self._set_preview_controls_enabled(True)

        if self.state.generation_session and self.state.generation_session.preview:
            action = "Regenerated" if regenerate else "Generated"
            self.preview_status_label.setText(f"Preview status: {action}")
            self.status_label.setText(f"Application Status: Preview {action.lower()}")
            self.approve_preview_button.setEnabled(True)
            self.regenerate_preview_button.setEnabled(True)

    def _ensure_generation_session(self):
        if not self.state.phone_session:
            raise ValueError("Phone session is required.")
        if (
            self.state.generation_session is None
            or self.state.generation_session.phone_session.session_id != self.state.phone_session.session_id
        ):
            self.state.generation_session = self.mvp_workflow.create_session_from_phone_session(self.state.phone_session)
        return self.state.generation_session

    def _show_generated_preview(self, preview_path: Path) -> None:
        pixmap = QPixmap(str(preview_path))
        if pixmap.isNull():
            raise ValueError("Generated preview could not be displayed.")
        self.generated_preview_label.setPixmap(
            pixmap.scaled(
                self.generated_preview_label.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
        )

    def _set_preview_controls_enabled(self, enabled: bool) -> None:
        self.generate_preview_button.setEnabled(enabled)
        has_preview = bool(self.state.generation_session and self.state.generation_session.preview)
        self.approve_preview_button.setEnabled(enabled and has_preview)
        self.regenerate_preview_button.setEnabled(enabled and has_preview)

    def _reset_preview_status(self) -> None:
        self.preview_progress.setRange(0, 100)
        self.preview_progress.setValue(0)
        self.generated_preview_label.clear()
        self.generated_preview_label.setText("No preview generated")
        self.preview_status_label.setText("Preview status: Pending")
        self.approve_preview_button.setEnabled(False)
        self.regenerate_preview_button.setEnabled(False)

    def _on_generate_marketplace_images(self) -> None:
        try:
            generation_session = self._ensure_generation_session()
            if generation_session.preview is None or not generation_session.preview.approved:
                raise ValueError("Approve a preview before generating marketplace images.")
            self.generate_button.setEnabled(False)
            self.download_zip_button.setEnabled(False)
            self.status_label.setText("Application Status: Generating marketplace images")
            QApplication.processEvents()
            self.mvp_workflow.generate_marketplace_images(generation_session)
            self._refresh_gallery()
        except ValueError as exc:
            logger.warning(str(exc))
            QMessageBox.warning(self, "Generation Failed", str(exc))
            self.status_label.setText("Application Status: Marketplace generation failed")
        finally:
            self.generate_button.setEnabled(True)

    def _on_download_zip(self) -> None:
        try:
            generation_session = self._ensure_generation_session()
            zip_path = self.mvp_workflow.export_zip(generation_session)
        except ValueError as exc:
            logger.warning(str(exc))
            QMessageBox.warning(self, "ZIP Export Failed", str(exc))
            return

        self.status_label.setText(f"Application Status: ZIP ready at {zip_path}")
        self.gallery_metadata_label.setText(f"{self.gallery_metadata_label.text()}\nZIP: {zip_path}")

    def _provider_status_message(self) -> str:
        provider = self.mvp_workflow.provider
        name = provider.config.provider_name
        if name == "mock":
            return "AI provider: MockProvider; no API key configured, no external AI calls"
        return f"AI provider: {name}"

    def _reset_gallery_status(self) -> None:
        if hasattr(self, "gallery_widget"):
            self.gallery_widget.clear()
        if hasattr(self, "gallery_metadata_label"):
            self.gallery_metadata_label.setText("Gallery: No generated images")
        if hasattr(self, "download_zip_button"):
            self.download_zip_button.setEnabled(False)

    def _refresh_gallery(self) -> None:
        if not self.state.generation_session:
            self._reset_gallery_status()
            return

        gallery = self.mvp_workflow.build_gallery(self.state.generation_session)
        self.gallery_widget.clear()
        for gallery_image in gallery.all_images:
            self.gallery_widget.add_thumbnail(gallery_image.file_path)

        preview_text = "Preview: yes" if gallery.preview else "Preview: no"
        metadata_lines = [
            f"Gallery: {gallery.image_count} generated images",
            preview_text,
        ]
        for image in gallery.images[:5]:
            dimensions = f"{image.dimensions[0]}x{image.dimensions[1]}" if image.dimensions else "unknown size"
            metadata_lines.append(f"{image.title}: {dimensions}, {image.provider}/{image.model}")
        if gallery.image_count > 5:
            metadata_lines.append(f"+ {gallery.image_count - 5} more images")

        self.gallery_metadata_label.setText("\n".join(metadata_lines))
        self.download_zip_button.setEnabled(gallery.image_count > 0)
        self.status_label.setText(f"Application Status: Gallery updated with {gallery.image_count} generated images")

    def _on_analyze_geometry(self) -> None:
        if not self.state.phone_session or not self.state.phone_session.images:
            QMessageBox.warning(
                self,
                "Phone Images Required",
                "Upload phone images before running geometry analysis.",
            )
            return

        if not self.state.phone_session.has_required_back_image:
            QMessageBox.warning(
                self,
                "Back Image Required",
                "Upload the back phone image before running geometry analysis.",
            )
            return

        self.geometry_progress.setRange(0, 0)
        self.geometry_status_label.setText("Geometry status: Analyzing")
        self.status_label.setText("Application Status: Geometry analysis running")
        QApplication.processEvents()

        try:
            geometry = self.geometry_engine.extract(self.state.phone_session)
        except ValueError as exc:
            logger.warning(str(exc))
            self.geometry_progress.setRange(0, 100)
            self.geometry_progress.setValue(0)
            self.geometry_status_label.setText("Geometry status: Failed")
            QMessageBox.warning(self, "Geometry Failed", str(exc))
            return

        self.state.set_geometry(geometry)
        self.geometry_progress.setRange(0, 100)
        self.geometry_progress.setValue(100)
        self._refresh_geometry_info()

        if geometry.confidence < self.GEOMETRY_CONFIDENCE_THRESHOLD:
            self.geometry_status_label.setText("Geometry status: Geometry requires better input images.")
            self.status_label.setText("Application Status: Geometry requires better input images.")
        else:
            self.geometry_status_label.setText("Geometry status: Geometry extraction completed successfully.")
            self.status_label.setText("Application Status: Geometry extraction completed successfully.")

    def _refresh_project_info(self) -> None:
        self.phone_count_label.setText(f"Phone Images Count: {self.state.phone_images_count}")
        self.design_status_label.setText(
            f"Design Uploaded: {'Yes' if self.state.design_uploaded else 'No'}"
        )
        if self.state.phone_session:
            session = self.state.phone_session
            self.session_id_label.setText(f"Phone Session: {session.session_id}")
            self.session_ready_label.setText(
                f"Back Image Required: {'Present' if session.has_required_back_image else 'Missing'}"
            )
            self.metadata_file_label.setText(f"Metadata File: {session.metadata_file}")

    def _reset_geometry_status(self) -> None:
        self.geometry_progress.setRange(0, 100)
        self.geometry_progress.setValue(0)
        self.outline_detected_label.setText("Outline detected: Pending")
        self.camera_detected_label.setText("Camera detected: Pending")
        self.flash_detected_label.setText("Flash detected: Pending")
        self.buttons_detected_label.setText("Buttons detected: Pending")
        self.thickness_estimated_label.setText("Thickness estimated: Pending")
        self.geometry_confidence_label.setText("Overall confidence: Pending")
        self.geometry_status_label.setText("Geometry status: Pending")

    def _refresh_geometry_info(self) -> None:
        if not self.state.geometry:
            self._reset_geometry_status()
            return

        geometry = self.state.geometry
        self.outline_detected_label.setText(
            f"Outline detected: {'Yes' if geometry.device_outline.detected else 'No'}"
        )
        self.camera_detected_label.setText(
            f"Camera detected: {'Yes' if geometry.camera.detected else 'No'}"
        )
        self.flash_detected_label.setText(
            f"Flash detected: {'Yes' if geometry.flash.detected else 'No'}"
        )
        self.buttons_detected_label.setText(f"Buttons detected: {len(geometry.buttons)}")
        self.thickness_estimated_label.setText(
            f"Thickness estimated: {'Yes' if geometry.estimated_thickness.detected else 'No'}"
        )
        self.geometry_confidence_label.setText(f"Overall confidence: {geometry.confidence:.2f}")

    def _refresh_phone_thumbnails(self) -> None:
        self.image_list_widget.clear()
        if not self.state.phone_session:
            return

        for view in PhoneView:
            stored_image = self.state.phone_session.images.get(view)
            if stored_image:
                self.image_list_widget.add_thumbnail(stored_image.thumbnail_path)

    def _style_sheet(self) -> str:
        return """
        #main_window {
            background-color: #121217;
            color: #f5f5f5;
            font-family: Inter, Arial, sans-serif;
        }
        #card {
            background-color: #1e1e28;
            border: 1px solid #2d2d3d;
            border-radius: 24px;
        }
        #card_title {
            font-size: 18px;
            font-weight: 700;
            color: #ffffff;
        }
        QPushButton {
            min-height: 48px;
            border-radius: 14px;
            padding: 0 20px;
            font-size: 15px;
            font-weight: 600;
        }
        #primary_button {
            background-color: #4b67f1;
            color: #ffffff;
        }
        #secondary_button {
            background-color: #31314e;
            color: #ffffff;
        }
        #generate_button {
            background-color: #00c2a0;
            color: #0f172a;
            min-width: 320px;
            font-size: 17px;
        }
        QPushButton:hover {
            opacity: 0.92;
        }
        QLabel#preview_label {
            background-color: #11111b;
            border: 1px dashed #3a3a5c;
            border-radius: 18px;
            color: #8f92a1;
        }
        QLabel#info_label {
            font-size: 14px;
            color: #c3c6df;
        }
        """
