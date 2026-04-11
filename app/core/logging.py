import logging
from logging.config import dictConfig


def init_logging() -> None:
    """Configure application-wide structured logging.

    Logs are emitted in a key-value style that is easy to parse and can
    be treated as structured by log aggregators.
    """

    logging_config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "structured": {
                "format": "time=%(asctime)s level=%(levelname)s logger=%(name)s %(message)s",
            }
        },
        "handlers": {
            "default": {
                "class": "logging.StreamHandler",
                "formatter": "structured",
            }
        },
        "root": {
            "level": "INFO",
            "handlers": ["default"],
        },
    }

    dictConfig(logging_config)
