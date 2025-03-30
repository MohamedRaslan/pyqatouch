import functools
import logging
import warnings

from ._settings import PYQATOUCH_LOGGER_NAME

# Set up logging
logger = logging.getLogger(PYQATOUCH_LOGGER_NAME)


def unofficial_endpoint(func):
    """Decorator to warn that a function uses an unofficial API endpoint."""

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        message = f"[UNOFFICIAL] {func.__name__} uses an unofficial API endpoint."
        warnings.warn(message, category=UserWarning, stacklevel=2)
        logger.warning(message)
        return func(*args, **kwargs)

    return wrapper


def deprecated_endpoint(func):
    """Decorator to warn that a function is deprecated."""

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        message = f"[DEPRECATED] {func.__name__} is deprecated and may stop working."
        warnings.warn(message, category=UserWarning, stacklevel=2)
        logger.warning(message)
        return func(*args, **kwargs)

    return wrapper
