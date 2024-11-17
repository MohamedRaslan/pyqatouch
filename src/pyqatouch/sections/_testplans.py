# pylint: disable=missing-module-docstring
import typing

import httpx

from ._base import QABase


class TestPlans(QABase):
    """Deals with QA Touch test plans

    Returns:
        TestPlans: object with all the available functionality related to test plans
    """

    # List Test Plans
    def get_list(
        self,
        project_key: str,
        plans_name: str,
        page: typing.Optional[int] = None,
    ) -> httpx.Response:
        """List of Test plans available for the project.

        Args:
            - project_key (Path): Your ID / Project Key / Value
            - plans_name (Query, optional):To get test plan based on the name provided
            - page (Query, optional): Pagination page number.

        Returns:
            Response: returns the result of type httpx.Response
        """
        params = {"page": page, "name": plans_name}
        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="get",
            end_point=f"getAllTestPlan/{project_key}",
            params=clean_params,
        )

    # Count Test Plans
    def get_count(
        self,
        project_key: str,
    ) -> httpx.Response:
        """Count of the total Test Plans available for the project.

        Args:
            - project_key (Path): Your ID / Project Key / Value

        Returns:
            Response: returns the result of type httpx.Response
        """

        return self._request(method="get", end_point=f"countTestPlan/{project_key}")
