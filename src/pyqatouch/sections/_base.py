# pylint: disable=missing-module-docstring

import logging
import time
import typing

import httpx
import pyrate_limiter
from httpx._types import HeaderTypes, QueryParamTypes, RequestContent, RequestData, RequestFiles
from rich.progress import (
    BarColumn,
    DownloadColumn,
    Progress,
    TextColumn,
    TimeRemainingColumn,
    TransferSpeedColumn,
)

from pyqatouch.utils import (
    QATouchAPIError,
    QATouchAuthenticationError,
    QATouchNotFoundError,
    QATouchRateLimitError,
    QATouchServerError,
)

from ..utils import LimiterTimeout


class QABase:
    """Base class to be inherited by other sections"""

    def __init__(
        self,
        client: httpx.Client,
        limiter: pyrate_limiter.Limiter,
        time_to_sleep: float,
        timeout: int = 60,
        logger: typing.Optional[logging.Logger] = None,
    ) -> None:
        self.__client = client
        self.__limiter = limiter
        self.__time_to_sleep = time_to_sleep
        self.__timeout = timeout
        self.__logger = logger or logging.getLogger(__name__)

    def _request(
        self,
        end_point: str,
        method: typing.Literal["get", "options", "head", "post", "put", "patch", "delete"] = "get",
        content: typing.Optional[RequestContent] = None,
        data: typing.Optional[RequestData] = None,
        files: typing.Optional[RequestFiles] = None,
        json: typing.Optional[typing.Any] = None,
        params: typing.Optional[QueryParamTypes] = None,
        headers: typing.Optional[HeaderTypes] = None,
        **kwargs: typing.Optional[typing.Any],
    ) -> httpx.Response:

        self.__logger.info(
            """
            Making a %s request to %s with the following: \n\
            - content: %s \n\
            - data: %s \n\
            - files: %s \n\
            - json: %s \n\
            - params: %s \n\
            """,
            method,
            f"{self.__client.base_url}/{end_point}",
            content,
            data,
            files,
            json,
            params,
        )
        try:
            counter = 0
            self.__logger.debug(
                "Checking that we are below the rate limit for the number of requests"
            )
            while self.__limiter.try_acquire(method) is False and counter < self.__timeout:
                time.sleep(self.__time_to_sleep)
                counter += 1
            if counter >= self.__timeout:
                self.__logger.debug(
                    "Timeout exception, waited for more than %s s",
                    f"{counter * self.__time_to_sleep}",
                )
                raise LimiterTimeout("Timeout exception waiting the rate limiter for so long")
            self.__logger.debug("We are below the rate limit and we can make our request")
        except pyrate_limiter.BucketFullException:
            self.__logger.error("RateLimiterError", exc_info=True)

        response: httpx.Response

        if method in ("get", "options", "head", "delete"):
            response = getattr(self.__client, method)(
                url=end_point,
                params=params,
                headers=headers,
                **kwargs,
            )
        else:
            response = getattr(self.__client, method)(
                url=end_point,
                content=content,
                data=data,
                files=files,
                json=json,
                params=params,
                headers=headers,
                **kwargs,
            )

        self.__validate_response(response)
        if response.is_error:
            self.__logger.error(
                """
                Returning a response with the following: \n\
                - status code: %s \n\
                - reason: %s \n\
                - time taken: %s \n\
                - data: %s \n\
                """,
                response.status_code,
                response.reason_phrase,
                response.elapsed,
                response.text,
            )
        else:
            self.__logger.debug(
                """
                Returning a response with the following: \n\
                - status code: %s \n\
                - reason: %s \n\
                - time taken: %s \n\
                - data: %s \n\
                """,
                response.status_code,
                response.reason_phrase,
                response.elapsed,
                response.text,
            )

        return response

    @classmethod
    def _get_clean_params(cls, params: dict) -> dict:
        """Removed any key form the dict that doesn't have a value

        Args:
            params (dict): Param dict to be cleaned

        Returns:
            dict: A cleaned copy from the original one
        """
        clean_params = params.copy()
        for key in params.keys():
            if not params[key]:
                clean_params.pop(key)

        return clean_params

    def __validate_response(self, response: httpx.Response) -> None:
        """
        Validate the HTTP response and raise exceptions for errors.

        Args:
            response (httpx.Response): The HTTP response object.

        Raises:
            QATouchAPIError: Base error for API issues.
            QATouchAuthenticationError: For 401 and 403 errors.
            QATouchNotFoundError: For 404 errors.
            QATouchRateLimitError: For 429 errors.
            QATouchServerError: For server-side errors (5xx).
        """
        if 200 <= response.status_code < 300:
            return  # Success, no action needed

        if response.status_code in {401, 403}:
            raise QATouchAuthenticationError(f"Authentication failed: {response.text}")
        elif response.status_code == 404:
            raise QATouchNotFoundError(f"Resource not found: {response.text}")
        elif response.status_code == 429:
            raise QATouchRateLimitError(f"Rate limit exceeded: {response.text}")
        elif 500 <= response.status_code < 600:
            raise QATouchServerError(f"Server error: {response.text}")
        else:
            raise QATouchAPIError(f"Unexpected error: {response.status_code} - {response.text}")

    @classmethod
    def _get_progress(cls) -> Progress:
        """Get arich progress bar
        Returns:
            Progress (rich.Progress): retun a progress bar to be used for upload/download of files
        """
        return Progress(
            TextColumn("[bold blue]{task.fields[filename]}", justify="right"),
            BarColumn(),
            "[progress.percentage]{task.percentage:>3.0f}%",
            "•",
            DownloadColumn(),
            "•",
            TransferSpeedColumn(),
            "•",
            TimeRemainingColumn(),
        )
