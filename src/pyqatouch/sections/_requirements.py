# pylint: disable=missing-module-docstring

import typing

import httpx

from ._base import QABase


class Requirements(QABase):
    """Deals with QA Touch requirements

    Returns:
        Requirements: object with all the available functionality related to requirements
    """

    # List Requirements
    def get_list(self, project_key: str, page: typing.Optional[int] = None) -> httpx.Response:
        """Provides the list of Requirements available for the project.

        Args:
            - project_key (Path): Your ID / Project Key / Value
            - page (int, optional):  Pagination page number

        Returns:
            Response: returns the QA touch response of type httpx.Response
        """
        params = {"page": page}

        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="get", end_point=f"getAllRequirements/{project_key}", params=clean_params
        )

    # Count Requirements
    def get_count(
        self,
        project_key: str,
    ) -> httpx.Response:
        """Count of the total Requirements available for the project.

        Args:
            - project_key (Path): Your ID / Project Key / Value

        Returns:
            Response: returns the result of type httpx.Response
        """

        return self._request(method="get", end_point=f"count/allRequirements/{project_key}")

    # List Requirement Documents
    def get_docs_list(self, project_key: str, page: typing.Optional[int] = None) -> httpx.Response:
        """Provides the list of Requirement Documents created for your domain.

        Args:
            - project_key (Path): Your ID / Project Key / Value
            - page (int, optional):  Pagination page number

        Returns:
            Response: returns the QA touch response of type httpx.Response
        """
        params = {"page": page}

        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="get", end_point=f"getAllRequirementDocuments/{project_key}", params=clean_params
        )

    # Create Requirement Document
    def create_requirement_doc(
        self,
        project_key: str,
        release_key: str,
        title: str,
    ) -> httpx.Response:
        """Create a new Requirement Document in your project.

        Args:
            - project_key (Query): Your ID / Project Key / Value under which the Requirement Document has to be created
            - release_key (Query): Provide the release key under which Requirement Document has to be created
            - title (Query): Title of the Requirement Document

        Returns:
            Response: returns the result of type httpx.Response
        """
        params = {
            "projectKey": project_key,
            "releaseKey": release_key,
            "title": title,
        }
        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="post",
            end_point="requirement/document",
            params=clean_params,
        )

    # Create Requirement
    def create_requirement(
        self, project_key: str, document_key: str, title: str, description: str
    ) -> httpx.Response:
        """Create a new Requirement Document in your project.

        Args:
            - project_key (Query): Your ID / Project Key / Value under which the Requirement Document has to be created
            - document_key (Query): Provide the document key under which Requirement has to be created
            - title (Query): Title of the Requirement Document
            - description (Query): Description of the Requirement

        Returns:
            Response: returns the result of type httpx.Response
        """
        params = {
            "projectKey": project_key,
            "documentKey": document_key,
            "title": title,
            "desc": description,
        }

        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="post",
            end_point="requirement",
            params=clean_params,
        )
