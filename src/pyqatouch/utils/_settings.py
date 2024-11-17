# pylint: disable=missing-module-docstring
import time
from importlib.metadata import version

QATOUCH_API_END_POINT = "https://api.qatouch.com/api/v1/"


PYQATOUCH_LOG_File = f"Py-Qatouch-v{version('pyqatouch')}-{time.strftime('%Y%m%d-%H%M%S')}.log"
PYQATOUCH_LOGGER_NAME = f'pyqatouch{version("pyqatouch")}'
