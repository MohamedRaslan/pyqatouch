import logging
import os
import typing

from ._settings import (
    PYQATOUCH_ENABLE_LOGGING,
    PYQATOUCH_INCLUDE_EXTERNAL_LOGS,
    PYQATOUCH_LOG_FILE,
    PYQATOUCH_LOG_FORMAT,
    PYQATOUCH_LOG_LEVEL,
    PYQATOUCH_LOGGER_NAME,
)

# Create a logger specific to the pyqatouch project
pyqatouch_logger = logging.getLogger(PYQATOUCH_LOGGER_NAME)
root_logger = logging.getLogger()  # Root logger for external libraries

# Clear the log file if it exists
# if PYQATOUCH_ENABLE_LOGGING and os.path.exists(PYQATOUCH_LOG_FILE):
#    with open(PYQATOUCH_LOG_FILE, "w", encoding="UTF-8") as log_file:
#        log_file.truncate(0)  # Clear the contents of the file

# Prevent root logger from handling duplicate logs
root_logger.handlers.clear()

if PYQATOUCH_ENABLE_LOGGING:
    # Set levels for the pyqatouch logger
    pyqatouch_logger.setLevel(getattr(logging, PYQATOUCH_LOG_LEVEL, logging.NOTSET))
    pyqatouch_logger.propagate = False  # Prevent duplicate logging from propagation

    # File handler for logging to a file
    file_handler = logging.FileHandler(PYQATOUCH_LOG_FILE)
    file_handler.setLevel(getattr(logging, PYQATOUCH_LOG_LEVEL, logging.WARNING))
    file_handler.setFormatter(logging.Formatter(PYQATOUCH_LOG_FORMAT))

    # Stream handler for logging to the console
    # stream_handler = logging.StreamHandler()
    # stream_handler.setLevel(getattr(logging, PYQATOUCH_LOG_LEVEL, logging.WARNING))
    # stream_handler.setFormatter(logging.Formatter(PYQATOUCH_LOG_FORMAT))

    # Attach handlers to the pyqatouch logger
    pyqatouch_logger.addHandler(file_handler)
    # pyqatouch_logger.addHandler(stream_handler)

    if PYQATOUCH_INCLUDE_EXTERNAL_LOGS:
        # Attach the same handlers to the root logger for external libraries
        root_logger.setLevel(getattr(logging, PYQATOUCH_LOG_LEVEL, logging.NOTSET))
        root_logger.addHandler(file_handler)
        # root_logger.addHandler(stream_handler)
    else:
        # Suppress external logs by adding a NullHandler to the root logger
        root_logger.addHandler(logging.NullHandler())
else:
    # If logging is disabled, suppress all logs
    pyqatouch_logger.addHandler(logging.NullHandler())
    root_logger.addHandler(logging.NullHandler())


# Utility function to update logger levels dynamically
def set_log_level(level: typing.Optional[str]) -> None:
    """
    Dynamically set the log level for the pyqatouch logger and optionally the root logger.

    Args:
        level (Optional[str]): The new log level (e.g., 'DEBUG', 'INFO', etc.).
    """
    if level:
        level = level.upper()
        pyqatouch_logger.setLevel(getattr(logging, level, logging.WARNING))
        for handler in pyqatouch_logger.handlers:
            handler.setLevel(getattr(logging, level, logging.WARNING))

        # Update root logger level only if external logs are included
        if PYQATOUCH_INCLUDE_EXTERNAL_LOGS:
            root_logger.setLevel(getattr(logging, level, logging.WARNING))
            for handler in root_logger.handlers:
                handler.setLevel(getattr(logging, level, logging.WARNING))
