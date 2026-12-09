"""pyqatouch: a Pythonic wrapper for the QA Touch API, with a CLI on top."""

from __future__ import annotations

from pyqatouch._version import __version__
from pyqatouch.aio import AsyncQATouch
from pyqatouch.config import Settings, load_settings
from pyqatouch.exceptions import (
    QATouchAPIError,
    QATouchAuthError,
    QATouchConfigError,
    QATouchConnectionError,
    QATouchError,
    QATouchNotFoundError,
    QATouchRateLimitError,
    QATouchServerError,
    QATouchValidationError,
)
from pyqatouch.export import ExportSummary, to_xml, write_report
from pyqatouch.flows import CaseFilter, FlowPlan, Flows
from pyqatouch.models import Page, Record
from pyqatouch.qatouch import QATouch
from pyqatouch.ratelimit import RateLimiter
from pyqatouch.statuses import STATUS_IDS, canonical_name, status_id, status_slug
from pyqatouch.utils import configure_logging

__all__ = [
    "STATUS_IDS",
    "AsyncQATouch",
    "CaseFilter",
    "ExportSummary",
    "FlowPlan",
    "Flows",
    "Page",
    "QATouch",
    "QATouchAPIError",
    "QATouchAuthError",
    "QATouchConfigError",
    "QATouchConnectionError",
    "QATouchError",
    "QATouchNotFoundError",
    "QATouchRateLimitError",
    "QATouchServerError",
    "QATouchValidationError",
    "RateLimiter",
    "Record",
    "Settings",
    "__version__",
    "canonical_name",
    "configure_logging",
    "load_settings",
    "status_id",
    "status_slug",
    "to_xml",
    "write_report",
]
