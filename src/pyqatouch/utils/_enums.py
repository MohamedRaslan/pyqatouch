# pylint: disable=missing-module-docstring
from enum import Enum


class TestRunStatus(Enum):
    """List Statuses for Test Run"""

    PASSED = "Passed"
    UNTESTED = "Untested"
    BLOCKED = "Blocked"
    RETEST = "Retest"
    FAILED = "Failed"
    NOT_APPLICABLE = "Not-Applicable"
    IN_PROGRESS = "In-Progress"

    def __str__(self) -> str:
        return str(self.value)


class DefectStatus(Enum):
    """List Defects Statuses"""

    NEW = "new"
    ASSIGNED = "assigned"
    OPEN = "open"
    FIXED = "fixed"
    RETEST = "retest"
    VERIFIED = "verified"
    REOPEN = "reopen"
    CLOSED = "closed"
    DUPLICATE = "duplicate"
    INVALID = "invalid"
    DEFERRED = "deferred"

    def __str__(self) -> str:
        return str(self.value)


class DefectSeverity(Enum):
    """List Defects Severity"""

    CRITICAL = "Critical"
    BLOCKER = "Blocker"
    MAJOR = "Major"
    MINOR = "Minor"
    TRIVIAL = "Trivial"

    def __str__(self) -> str:
        return str(self.value)


class DefectType(Enum):
    """List Defects Issue Type"""

    NOT_APPLICABLE = "Not Applicable"
    UI_DESIGN = "UI/Design"
    PERFORMANCE = "Performance"
    VALIDATIONS = "Validations"
    FUNCTIONALITY = "Functionality"
    SEO = "SEO"
    CONSOLE_ERROR = "Console Error"
    SERVER_ERROR = "Server Error"
    TRACKING = "Tracking"
    SECURITY = "Security"
    USABILITY = "Usability"
    CONTENT_OR_TYPOS = "Content or Typos"
    OTHER = "Other"

    def __str__(self) -> str:
        return str(self.value)


class DefectEnvironment(Enum):
    """List Defects Environments"""

    QA = "QA"
    STAGING = "Staging"
    DEVELOPMENT = "Development"
    PRODUCTION = "Production"
    UAT = "UAT"
    BETA = "Beta"

    def __str__(self) -> str:
        return str(self.value)


class DefectPriority(Enum):
    """List Defects Priority"""

    SHOW_STOPPER = "Show stopper"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"

    def __str__(self) -> str:
        return str(self.value)
