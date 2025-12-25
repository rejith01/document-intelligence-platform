import logging
from app.core.config import settings

LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"


def setup_logging():
    log_level = logging.getLevelNamesMapping()[settings.log_level.upper()]

    logging.basicConfig(
        level=log_level,
        format=LOG_FORMAT,
    )

    logging.getLogger("app").setLevel(log_level)
