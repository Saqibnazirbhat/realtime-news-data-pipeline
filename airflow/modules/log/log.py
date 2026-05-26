import logging
import os
import sys

DEFAULT_LOG_LEVEL = "INFO"
LOG_FORMAT = (
    "%(asctime)s | %(levelname)-8s | %(name)s | "
    "%(filename)s:%(lineno)d | %(message)s"
)
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


class Logger:
    """Centralised, idempotent logging configuration.

    The log level is read once from the ``LOG_LEVEL`` environment variable
    (defaulting to ``INFO``) so verbosity can be tuned per environment
    without code changes. Handlers are attached a single time to avoid the
    duplicate-log-line problem that occurs when modules are re-imported.
    """

    _configured = False

    def __init__(self):
        if not Logger._configured:
            self._configure_root_logger()

    @staticmethod
    def _resolve_level():
        level_name = os.getenv("LOG_LEVEL", DEFAULT_LOG_LEVEL).upper()
        return getattr(logging, level_name, logging.INFO)

    def _configure_root_logger(self):
        root_logger = logging.getLogger()
        root_logger.setLevel(self._resolve_level())

        # Reset handlers so repeated imports do not stack duplicates.
        root_logger.handlers.clear()

        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))
        root_logger.addHandler(handler)

        Logger._configured = True
        root_logger.debug("Logger initialised at level %s", logging.getLevelName(root_logger.level))

    def get_logger(self, name):
        return logging.getLogger(name)


def log(cls):
    """Class decorator that attaches a configured logger named after the class."""
    cls.logger = Logger().get_logger(cls.__name__)
    return cls
