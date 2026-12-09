"""One object per QA Touch area, all sharing the client's session."""

from __future__ import annotations

from pyqatouch.sections.attachments import Attachments
from pyqatouch.sections.defects import Defects
from pyqatouch.sections.modules import Modules
from pyqatouch.sections.projects import Projects
from pyqatouch.sections.releases import Releases
from pyqatouch.sections.reports import Reports
from pyqatouch.sections.requirements import Requirements
from pyqatouch.sections.results import Results
from pyqatouch.sections.testcases import TestCases
from pyqatouch.sections.testplans import TestPlans
from pyqatouch.sections.testruns import TestRuns
from pyqatouch.sections.workspaces import Workspaces

__all__ = [
    "Attachments",
    "Defects",
    "Modules",
    "Projects",
    "Releases",
    "Reports",
    "Requirements",
    "Results",
    "TestCases",
    "TestPlans",
    "TestRuns",
    "Workspaces",
]
