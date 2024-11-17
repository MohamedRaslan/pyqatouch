# pylint: disable=missing-module-docstring
import typing

import httpx

from ._base import QABase


class Workspaces(QABase):
    """Deals with QA Touch Workspace

    Returns:
        Workspaces: object with all the available functionality related to workspaces
    """

    # List Workspace/Group/Team
    def get_list(
        self,
        page: typing.Optional[int] = None,
    ) -> httpx.Response:
        """List of workspaces available for the project.

        Args:
            - page (Query, optional): Pagination page number.

        Returns:
            Response: returns the result of type httpx.Response
        """
        params = {"page": page}
        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="get",
            end_point="getAllWorkspace",
            params=clean_params,
        )
