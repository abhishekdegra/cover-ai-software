import json
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT_DIR / ".env"
load_dotenv(ENV_PATH)

APP_NAME = os.getenv("APP_NAME", "AI Phone Cover Generator")
WINDOW_WIDTH = int(os.getenv("WINDOW_WIDTH", "1400"))
WINDOW_HEIGHT = int(os.getenv("WINDOW_HEIGHT", "900"))
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
AI_PROVIDER = os.getenv("AI_PROVIDER", "mock").strip().lower()
AI_PREVIEW_MODEL = os.getenv("AI_PREVIEW_MODEL", "mock-preview")
AI_FINAL_MODEL = os.getenv("AI_FINAL_MODEL", "mock-marketplace")
AI_OUTPUT_COUNT = int(os.getenv("AI_OUTPUT_COUNT", "12"))
AI_TIMEOUT_SECONDS = int(os.getenv("AI_TIMEOUT_SECONDS", "60"))
AI_MAX_RETRIES = int(os.getenv("AI_MAX_RETRIES", "2"))
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
BFL_API_KEY = os.getenv("BFL_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")


def _project_path_from_env(name: str, default: str) -> Path:
    configured_path = Path(os.getenv(name, default)).expanduser()
    if configured_path.is_absolute():
        return configured_path.resolve()
    return (ROOT_DIR / configured_path).resolve()


OUTPUT_DIR = _project_path_from_env("OUTPUT_DIR", "output")
TEMP_DIR = _project_path_from_env("TEMP_DIR", "temp")
LOGS_DIR = _project_path_from_env("LOGS_DIR", "logs")
PHONE_SESSIONS_DIR = TEMP_DIR / "phone_sessions"

DATA_DIR = ROOT_DIR / "data"
PROJECT_INFO_FILE = DATA_DIR / "project_info.json"

PROJECT_INFO = {}
if PROJECT_INFO_FILE.exists():
    with PROJECT_INFO_FILE.open("r", encoding="utf-8") as handle:
        PROJECT_INFO = json.load(handle)
