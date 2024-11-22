# pylint: disable=missing-module-docstring

from __future__ import annotations

import logging
import typing
from importlib.metadata import version
from types import TracebackType

import httpx
from pyrate_limiter import Duration, Limiter, Rate

from pyqatouch.sections import (
    Defects,
    Projects,
    Releases,
    Requirements,
    TestCases,
    TestPlans,
    TestRuns,
    Workspaces,
)

from .utils import QATOUCH_API_END_POINT, pyqatouch_logger


class QATouch:
    def __init__(
        self,
        domain: str,
        api_token: str,
        rate_limit: int = 50,
        base_url: typing.Optional[str] = None,
    ):
        """_summary_

        Args:
            domain (str): Your QA touch domain
            api_token (str): Your personal api token from  QA touch domain
            rate_limit (int, optional): API rate limit per minute. Defaults to 50 requests per minute.
        """

        self.__logger = pyqatouch_logger or logging.getLogger(__name__)
        # Set the domain , api_token as default headers with each request.
        self.__headers = {
            "domain": domain,
            "api-token": api_token,
            "user-agent": f'QA Touch Python Client/V{version("pyqatouch")}',
        }
        self.__base_url = base_url or QATOUCH_API_END_POINT

        rate = Rate(rate_limit, Duration.MINUTE)
        self.__limiter = Limiter(rate, raise_when_fail=False)
        self.__time_to_sleep = rate_limit / 60

        self.__client = httpx.Client(headers=self.__headers, base_url=self.__base_url)

        self.__projects = Projects(
            client=self.__client,
            limiter=self.__limiter,
            time_to_sleep=self.__time_to_sleep,
            logger=self.__logger,
        )
        self.__testruns = TestRuns(
            client=self.__client,
            limiter=self.__limiter,
            time_to_sleep=self.__time_to_sleep,
            logger=self.__logger,
        )
        self.__testplans = TestPlans(
            client=self.__client,
            limiter=self.__limiter,
            time_to_sleep=self.__time_to_sleep,
            logger=self.__logger,
        )
        self.__defects = Defects(
            client=self.__client,
            limiter=self.__limiter,
            time_to_sleep=self.__time_to_sleep,
            logger=self.__logger,
        )
        self.__requirements = Requirements(
            client=self.__client,
            limiter=self.__limiter,
            time_to_sleep=self.__time_to_sleep,
            logger=self.__logger,
        )
        self.__testcases = TestCases(
            client=self.__client,
            limiter=self.__limiter,
            time_to_sleep=self.__time_to_sleep,
            logger=self.__logger,
        )
        self.__releases = Releases(
            client=self.__client,
            limiter=self.__limiter,
            time_to_sleep=self.__time_to_sleep,
            logger=self.__logger,
        )

        self.__workspaces = Workspaces(
            client=self.__client,
            limiter=self.__limiter,
            time_to_sleep=self.__time_to_sleep,
            logger=self.__logger,
        )

    def __enter__(self) -> QATouch:
        return self

    @property
    def projects(self) -> Projects:
        """Deals with QA Touch projects

        Returns:
            Projects: object with all the available functionality related to projects
        """
        return self.__projects

    @property
    def defects(self) -> Defects:
        """Deals with QA Touch defects

        Returns:
            Defects: object with all the available functionality related to defects
        """
        return self.__defects

    @property
    def testruns(self) -> TestRuns:
        """Deals with QA Touch test runs

        Returns:
            TestRuns: object with all the available functionality related to test runs
        """
        return self.__testruns

    @property
    def testplans(self) -> TestPlans:
        """Deals with QA Touch test plans

        Returns:
            TestPlans: object with all the available functionality related to test plans
        """
        return self.__testplans

    @property
    def workspaces(self) -> Workspaces:
        """Deals with QA Touch workspaces

        Returns:
            Workspaces: object with all the available functionality related to workspace
        """
        return self.__workspaces

    @property
    def releases(self) -> Releases:
        """Deals with QA Touch releases

        Returns:
            Releases: object with all the available functionality related to releases
        """
        return self.__releases

    @property
    def requirements(self) -> Requirements:
        """Deals with QA Touch requirements

        Returns:
            Requirements: object with all the available functionality related to requirements
        """
        return self.__requirements

    @property
    def testcases(self) -> TestCases:
        """Deals with QA Touch test cases

        Returns:
            TestCases: object with all the available functionality related to test cases
        """
        return self.__testcases

    def __exit__(
        self,
        exc_type: typing.Optional[typing.Type[BaseException]],
        exc_val: typing.Optional[BaseException],
        exc_tb: typing.Optional[TracebackType],
    ) -> bool:
        """
        Ensures proper cleanup of resources when exiting the context.

        Args:
            exc_type (Optional[Type[BaseException]]): The exception type, if raised.
            exc_val (Optional[BaseException]): The exception value, if raised.
            exc_tb (Optional[TracebackType]): The traceback object, if raised.

        Returns:
            bool: If True, suppresses the exception. Otherwise, the exception propagates.
        """
        try:
            self.__client.close()
        except Exception as e:
            self.__logger.error("Failed to close httpx.Client: %s", e, exc_info=True)

        # If an exception occurred, do not suppress it
        return exc_type is None
