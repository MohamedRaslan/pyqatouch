# pylint: disable=missing-module-docstring

import os
import typing

import httpx

from pyqatouch.utils._progress import _append_progress_files

from ._base import QABase


class Defects(QABase):
    """Deals with QA Touch defects

    Returns:
        Defects: object with all the available functionality related to defects
    """

    # List Defects
    def get_list(self, project_key: str, page: typing.Optional[int] = None) -> httpx.Response:
        """Provides the list of Defects available for the project.

        Args:
            - project_key (Path): Your ID / Project Key / Value
            - page (int, optional):  Pagination page number

        Returns:
            Response: returns the QA touch response of type httpx.Response
        """
        params = {"page": page}

        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="get", end_point=f"getAllDefects/{project_key}", params=clean_params
        )

    # List Defects Statuses
    def get_available_statuses(self) -> httpx.Response:
        """Provides the list of available defect statuses.

        Returns:
            Response: returns the QA touch response of type httpx.Response
        """
        return self._request(method="get", end_point="defects/status")

    # List Defects Severity
    def get_available_severities(self) -> httpx.Response:
        """Provides the list of available defect severity.

        Returns:
            Response: returns the QA touch response of type httpx.Response
        """
        return self._request(method="get", end_point="defects/severity")

    # List Defects Issue Type
    def get_available_issue_types(self) -> httpx.Response:
        """Provides the list of available defect Issue Type.

        Returns:
            Response: returns the QA touch response of type httpx.Response
        """
        return self._request(method="get", end_point="defects/issueType")

    # List Defects Environments
    def get_available_environments(self) -> httpx.Response:
        """Provides the list of available defect environments.

        Returns:
            Response: returns the QA touch response of type httpx.Response
        """
        return self._request(method="get", end_point="defects/environment")

    # List Defects Priority
    def get_available_priorities(self) -> httpx.Response:
        """Provides the list of available defect priority.

        Returns:
            Response: returns the QA touch response of type httpx.Response
        """
        return self._request(method="get", end_point="defects/priority")

    # Count Defects
    def get_count(
        self,
        project_key: str,
    ) -> httpx.Response:
        """Count of the total Defects available for the project.

        Args:
            - project_key (Path): Your ID / Project Key / Value

        Returns:
            Response: returns the result of type httpx.Response
        """

        return self._request(method="get", end_point=f"count/allDefects/{project_key}")

    # TODO https://www.python-httpx.org/advanced/#monitoring-upload-progress
    # Create Defect
    # Create Defect - Multi File Attachment
    def create_defect(
        self,
        project_key: str,
        priority: str,
        title: str,
        files_paths: typing.Optional[typing.Sequence[typing.Union[str, os.PathLike]]] = None,
    ) -> httpx.Response:
        """Create a new Defect in your project with or without attachments.

        Args:
            - project_key (Query): Your ID/ Project Key/ Value under which the Defect to be created
            - priority (Query): Priority to be given to the Defect
            - title (Query): Title of the Defect
            - files_paths (array of str or paths, optional): Array of the paths to the files you want to upload


        Returns:
            Response: returns the result of type httpx.Response
        """
        params = {
            "projectKey": project_key,
            "priority": priority,
            "issueSummary": title,
        }
        clean_params = QABase._get_clean_params(params)

        response: httpx.Response
        files = []
        if files_paths:
            progress = self._get_progress()
            with progress:
                files = _append_progress_files(files_paths=files_paths, progress=progress)
                try:
                    # Make the POST request with files
                    response = self._request(
                        method="post",
                        end_point="testRunResults/add/results",
                        params=clean_params,
                        files=files,
                    )
                finally:
                    # Close all opened files
                    if files:
                        for _, (_, stream, _) in files:
                            stream.close()
        else:
            response = self._request(method="post", end_point="defects", params=clean_params)
        return response
