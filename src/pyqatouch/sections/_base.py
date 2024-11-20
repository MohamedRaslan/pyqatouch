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
                    f"Timeout exception, waited for more than {counter * self.__time_to_sleep}s"
                )
                raise LimiterTimeout("Timeout exception waiting the rate limiter for so long")
            self.__logger.debug("We are below the rate limit and we can make our request")
        except pyrate_limiter.BucketFullException:
            self.__logger.error("RateLimiterError", exc_info=True)

        response: httpx.Response

        self.__logger.debug(
            """
            Making a %s request to the following end point %s with the following: \n\
            - content: %s \n\
            - data: %s \n\
            - files: %s \n\
            - json: %s \n\
            - params: %s \n\
            """,
            method,
            end_point,
            content,
            data,
            files,
            json,
            params,
        )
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

    """Get arich progress bar

    Returns:
        Progress (rich.Progress): retun a progress bar to be used for upload/download of files
    """

    def _get_progress(self) -> Progress:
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
