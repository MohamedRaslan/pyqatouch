# pylint: disable=missing-module-docstring

import typing

import httpx

from ._base import QABase


class Releases(QABase):
    """Deals with QA Touch releases

    Returns:
        Releases: object with all the available functionality related to releases
    """

    # Create Project
    def create_new_project(self, name: str) -> httpx.Response:
        """Create a new project in your domain.

        Args:
            name (str): Your project name

        Returns:
            Response: returns the QA touch response of type httpx.Response
        """
        params = {"name": name}

        clean_params = QABase._get_clean_params(params)

        return self._request(method="post", end_point="project", params=clean_params)

    # List Releases
    def get_list(
        self,
        project_key: str,
        page: typing.Optional[int] = None,
    ) -> httpx.Response:
        """Provides the list of Releases available for the project.

        Args:
            - project_key (Path): Your ID / Project Key / Value
            - page (Query, optional): Pagination page number.

        Returns:
            Response: returns the result of type httpx.Response
        """
        params = {"page": page}
        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="get",
            end_point=f"getAllMilestones/{project_key}",
            params=clean_params,
        )

    # Count Releases
    def get_count(
        self,
        project_key: str,
    ) -> httpx.Response:
        """Count of the total Releases available for the project.

        Args:
            - project_key (Path): Your ID / Project Key / Value

        Returns:
            Response: returns the result of type httpx.Response
        """

        return self._request(method="get", end_point=f"count/allMilestones/{project_key}")

    # Create Release
    def create_release(
        self,
        project_key: str,
        title: str,
        page: typing.Optional[int] = None,
    ) -> httpx.Response:
        """Create a new Release in your project.

        Args:
            - project_key (Query): Your ID/ Project Key/ Value under which the Module to be created
            - title (Query): Name of the release to be created
            - page (Query, optional): Pagination page number

        Returns:
            Response: returns the result of type httpx.Response
        """
        params = {
            "projectKey": project_key,
            "milestone": title,
            "page": page,
        }
        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="post",
            end_point="milestone",
            params=clean_params,
        )
