from pathlib import Path

from loguru import logger

from config.settings import LOG_LEVEL, LOGS_DIR

LOGS_DIR.mkdir(parents=True, exist_ok=True)
logger.remove()
logger.add(LOGS_DIR / "app.log", level=LOG_LEVEL, rotation="10 MB", retention="7 days", enqueue=True)
logger.add(lambda msg: print(msg, end=""), level=LOG_LEVEL)

logger.info("Logger initialized")
