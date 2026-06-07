import logging
import os
from logging.handlers import TimedRotatingFileHandler

_LOG_DIR = "logs"
_LOG_FILE = os.path.join(_LOG_DIR, "financial_agent.log")
_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


class AppLogger:
    _instance = None

    def __new__(cls, name: str = "financial_agent"):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, name: str = "financial_agent"):
        if self._initialized:
            return
        self._initialized = True

        os.makedirs(_LOG_DIR, exist_ok=True)

        self._logger = logging.getLogger(name)
        self._logger.setLevel(logging.DEBUG)

        if not self._logger.handlers:
            file_handler = TimedRotatingFileHandler(
                _LOG_FILE,
                when="midnight",
                interval=1,
                backupCount=30,
                encoding="utf-8",
            )
            file_handler.setLevel(logging.DEBUG)
            file_handler.setFormatter(logging.Formatter(_LOG_FORMAT, _DATE_FORMAT))

            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)
            console_handler.setFormatter(logging.Formatter(_LOG_FORMAT, _DATE_FORMAT))

            self._logger.addHandler(file_handler)
            self._logger.addHandler(console_handler)

    @property
    def logger(self) -> logging.Logger:
        return self._logger


logger = AppLogger().logger
