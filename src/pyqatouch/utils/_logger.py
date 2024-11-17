# pylint: disable=missing-module-docstring
import logging
import os
import typing

from ._settings import PYQATOUCH_LOGGER_NAME, PYQATOUCH_LOG_File

CRITICAL = 50
FATAL = CRITICAL
ERROR = 40
WARNING = 30
WARN = WARNING
INFO = 20
DEBUG = 10
NOTSET = 0

__nameToLevel = {
    "CRITICAL": CRITICAL,
    "FATAL": FATAL,
    "ERROR": ERROR,
    "WARN": WARNING,
    "WARNING": WARNING,
    "INFO": INFO,
    "DEBUG": DEBUG,
    "NOTSET": NOTSET,
}


__LOG_LEVEL = os.environ.get("PYQATOUCH___LOG_LEVEL", "warning").upper()

# Create a custom logger
logger = logging.getLogger(PYQATOUCH_LOGGER_NAME)

# Create handler
__handler: typing.Union[logging.FileHandler, logging.NullHandler]

if __LOG_LEVEL != "DISABLED":
    __handler = logging.FileHandler(PYQATOUCH_LOG_File)
    if __nameToLevel.get(__LOG_LEVEL):
        __handler.setLevel(__LOG_LEVEL)
    else:
        raise AssertionError(
            f"Invalid value for environment variable PYQATOUCH___LOG_LEVEL: {__LOG_LEVEL}"
        )
else:
    __handler = logging.NullHandler()

logger.addHandler(__handler)
