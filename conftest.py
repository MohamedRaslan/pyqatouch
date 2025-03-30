# pylint: disable=missing-module-docstring,missing-function-docstring
import datetime
import os
import typing

import pytest
import pytest_html
from _pytest.config import Config
from pytest_html.report import Report
from pytest_metadata.plugin import metadata_key

from pyqatouch.qatouch import QATouch

# pylint: disable=line-too-long
pytest.global_qatouch_project_key: typing.Optional[str] = None  # type: ignore[misc]
pytest.global_qatouch_project_name: typing.Optional[str] = "PyQATouch-Testing-Project"  # type: ignore[misc]


def pytest_configure(config: Config) -> None:
    config.stash[metadata_key]["foo"] = "bar"


def pytest_html_report_title(report: Report) -> None:
    report.title = "Py QA Touch Test Result"


# pylint: disable=unused-argument
def pytest_html_results_summary(
    prefix: typing.List[typing.Any],
    summary: typing.List[typing.Any],
    postfix: typing.List[typing.Any],
) -> None:
    prefix.extend(["<p>Python API wrapper for (QA Touch) with CLI support</p>"])


@pytest.fixture(scope="session")
def qatouch_client() -> QATouch:
    with QATouch(
        domain=str(os.environ.get("QATOUCH_DOMAIN")),
        api_token=str(os.environ.get("QATOUCH_API_TOKEN")),
    ) as qatouch:
        yield qatouch


# TODO (Change and Fix)
@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo[None]) -> pytest.TestReport:
    outcome = yield
    report = outcome.get_result()
    extras = getattr(report, "extras", [])

    test_fn = item.obj  # type: ignore[attr-defined]
    docstring = test_fn.__doc__
    if docstring:
        report.nodeid = docstring

    if report.when == "call":
        # always add url to report
        extras.append(pytest_html.extras.url("http://api.qatouch.com/api/v1/"))
        xfail = hasattr(report, "wasxfail")
        if (report.skipped and xfail) or (report.failed and not xfail):
            # only add additional html on failure
            extras.append(pytest_html.extras.html("<div>Additional HTML</div>"))
        report.extras = extras


def pytest_html_duration_format(duration: float) -> str:
    duration_timedelta = datetime.timedelta(seconds=duration)
    time = datetime.datetime(1, 1, 1) + duration_timedelta
    return time.strftime("%H:%M:%S")
