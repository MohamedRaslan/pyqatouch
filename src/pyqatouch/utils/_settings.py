# pylint: disable=missing-module-docstring
import os
from importlib.metadata import version

QATOUCH_API_END_POINT = "https://api.qatouch.com/api/v1/"


# Default log settings
PYQATOUCH_LOG_FILE = f"PyQatouch-v{version('pyqatouch')}.log"
# PYQATOUCH_LOG_FILE = f"PyQatouch-v{version('pyqatouch')}-{time.strftime('%Y%m%d-%H%M%S')}.log"
PYQATOUCH_LOGGER_NAME = "pyqatouch"
PYQATOUCH_ENABLE_LOGGING = os.environ.get("ENABLE_LOGGING", "true").lower() in {"true", "1"}
PYQATOUCH_LOG_LEVEL = os.environ.get("PYQATOUCH_LOG_LEVEL", "WARNING").upper()
PYQATOUCH_LOG_FORMAT = os.environ.get(
    "PYQATOUCH_LOG_FORMAT", "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
PYQATOUCH_INCLUDE_EXTERNAL_LOGS = os.environ.get(
    "PYQATOUCH_INCLUDE_EXTERNAL_LOGS", "true"
).lower() in {"true", "1"}
