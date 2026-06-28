from PySide6.QtWidgets import QApplication

from config.settings import APP_NAME, LOGS_DIR, OUTPUT_DIR, PHONE_SESSIONS_DIR, TEMP_DIR
from src.core.logger import logger
from src.geometry.geometry_engine import GeometryEngine
from src.models.app_state import AppState
from src.services.file_service import FileService
from src.ui.main_window import MainWindow
from src.vision.engine import PhoneVisionEngine


def ensure_runtime_directories() -> None:
    FileService.ensure_directories([OUTPUT_DIR, TEMP_DIR, LOGS_DIR, PHONE_SESSIONS_DIR])
    logger.info(f"Ensured directories: {OUTPUT_DIR}, {TEMP_DIR}, {LOGS_DIR}, {PHONE_SESSIONS_DIR}")


def run_application() -> None:
    logger.info("Application startup")
    ensure_runtime_directories()

    state = AppState(output_dir=OUTPUT_DIR, temp_dir=TEMP_DIR, logs_dir=LOGS_DIR)
    vision_engine = PhoneVisionEngine(PHONE_SESSIONS_DIR)
    geometry_engine = GeometryEngine()
    app = QApplication([])
    app.setApplicationName(APP_NAME)
    window = MainWindow(state, vision_engine, geometry_engine)
    window.show()
    app.exec()


if __name__ == "__main__":
    run_application()
