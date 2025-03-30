# pylint: disable=missing-module-docstring
import typing

import httpx

from ..utils._decorators import unofficial_endpoint

from ._base import QABase


class Projects(QABase):
    """Deals with QA Touch projects

    Returns:
        Projects: object with all the available functionality related to projects
    """

    # List All Projects
    def get_list(self, page: typing.Optional[int] = None) -> httpx.Response:
        """List all your QA Touch projects .

        Args:
            page (int, optional):  Pagination page number

        Returns:
            Response: returns the QA touch response of type httpx.Response
        """
        params = {"page": page}

        clean_params = QABase._get_clean_params(params)

        return self._request(method="get", end_point="getAllProjects", params=clean_params)

    # Project - Test Case / Milestone / Defect Counts
    def get_project_summary(
        self, project_key: str, page: typing.Optional[int] = None
    ) -> httpx.Response:
        """Provides the particular project detail with Test Case / Milestone / Defect Counts.

        Args:
            - project_key (Path): Your ID / Project Key / Value
            - page (int, optional):  Pagination page number

        Returns:
            Response: returns the QA touch response of type httpx.Response
        """
        params = {"page": page}

        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="get", end_point=f"getAllProjects/{project_key}", params=clean_params
        )

    # Count Projects
    def get_count(self) -> httpx.Response:
        """Count of the total projects available.

        Returns:
            Response: returns the QA touch response of type httpx.Response
        """
        return self._request(method="get", end_point="count/allProjects")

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

    ###########################
    ## Unofficial End Points ##
    ###########################

    # TODO THIS NOT WORKING
    # Delete a project
    @unofficial_endpoint
    def _delete_project(
        self,
        project_key: str,
        archive: bool = False,
    ) -> httpx.Response:
        """Delete or Archive a project from your domain.

        Args:
            - project_key (Query): Your ID/ Project Key/ Value under which the Module to be created
            - archive (bool): If True, the project will be archived instead of deleted.
            - page (Query, optional): Pagination page number

        Returns:
            Response: returns the result of type httpx.Response
        """

        # Endpoint for deleting/archiving projects
        end_point = "project/delete"

        # Parameters for the request
        params = {
            "pid": project_key,
            "del": "archived" if archive else True,
        }

        # Send the request and validate the response
        return self._request(
            method="post",
            end_point=end_point,
            json=params,
            # follow_redirects=True,
        )


# TODO Remove this after testing
# responses
# create project

"""
Body: {
    "success": true,
    "data": [
        {
            "project_name": "pyqtouch project 1",
            "project_url": "",
            "project_desc": "",
            "project_status": "active",
            "user_id": 12650,
            "default_access_role": 0,
            "client_id": 6336,
            "workspace_id": 398,
            "logo_ext": "",
            "created_at": {
                "date": "2024-11-25 05:08:05.829280",
                "timezone_type": 3,
                "timezone": "UTC"
            },
            "created_time": {
                "date": "2024-11-25 05:08:05.829285",
                "timezone_type": 3,
                "timezone": "UTC"
            }
        }
    ]
}
"""
