# pylint: disable=missing-module-docstring

import typing

import httpx

from ._base import QABase


class TestCases(QABase):
    """Deals with QA Touch test cases

    Returns:
        TestCases: object with all the available functionality related to test cases
    """

    # List Test Cases
    # List Test Cases - Pagination
    def get_list(
        self,
        project_key: str,
        page: typing.Optional[int] = None,
        module_key: typing.Optional[str] = None,
        mode: typing.Optional[typing.Literal["Automation", "Manual"]] = None,
        view: typing.Optional[typing.Literal["Automation", "Manual"]] = None,
        requirement_key: typing.Optional[str] = None,
    ) -> httpx.Response:
        """Provides the list of test cases available for the project.

        Args:
            - project_key (Path): Your ID / Project Key / Value
            - page (Query, optional): Pagination page number.
            - module_key (Query, optional): To list all test cases for a particular module.
            - mode (Query, optional): To list all test cases based on the provided mode which is one of ["Automation" , "Manual"].
            - view (Query, optional): To display the count/list of test cases based on the value which
                can either be ["Count" , "List"] count (will give the count of test cases) or list (will give the list of test cases).
            - requirement_key (Query, optional): To list all test cases which are present under the provided requirements.

        Note:
            The above parameters [module_key,mode,view,requirement_key] can be used only one at a time and can't be requested with multiple parameters.
            The view parameter can only be used with mode parameter.

        Returns:
            Response: returns the result of type httpx.Response
        """
        params = {
            "page": page,
            "moduleKey": module_key,
            "mode": mode,
            "view": view,
            "requirementKey": requirement_key,
        }
        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="get", end_point=f"getAllTestCases/{project_key}", params=clean_params
        )

    # Count Test Cases
    def get_count(
        self,
        project_key: str,
    ) -> httpx.Response:
        """Count of the total test cases available for the project.

        Args:
            - project_key (Path): Your ID / Project Key / Value


        Returns:
            Response: returns the result of type httpx.Response
        """

        return self._request(method="get", end_point=f"count/allTestCases/{project_key}")

    # Test Cases - Custom Fields
    def get_test_case_detail(
        self,
        project_key: str,
        case_id: str,
        page: typing.Optional[int] = None,
    ) -> httpx.Response:
        """Test Case detail with mapped custom fields information.

        Args:
            - project_key (Path): Your ID / Project Key / Value
            - case_id (Path): Your test case id
            - page (Query, optional): Pagination page number.

        Returns:
            Response: returns the result of type httpx.Response
        """
        params = {"page": page}
        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="get",
            end_point=f"getTestCasesDetail/{project_key}/{case_id}",
            params=clean_params,
        )

    # Test Cases - Steps Template
    def get_test_case_steps(
        self,
        case_id: str,
        page: typing.Optional[int] = None,
    ) -> httpx.Response:
        """Test Case detail with Steps detail.

        Args:
            - case_id (Path): Your test case id
            - page (Query, optional): Pagination page number.

        Returns:
            Response: returns the result of type httpx.Response
        """
        params = {"page": page}
        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="get",
            end_point=f"getTestCasesSteps/{case_id}",
            params=clean_params,
        )

    # List all Modules
    def get_modules_list(
        self,
        project_key: str,
        page: typing.Optional[int] = None,
    ) -> httpx.Response:
        """Provides the list of Modules available for the project.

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
            end_point=f"getAllModules/{project_key}",
            params=clean_params,
        )

    # Create Module
    def create_module(
        self,
        project_key: str,
        module_name: str,
        parent_module_key: typing.Optional[str] = None,
        page: typing.Optional[int] = None,
    ) -> httpx.Response:
        """Create a new module in your project for Test Case.

        Args:
            - project_key (Query): Your ID / Project Key / Value under which the Module to be created
            - module_name (Query): Name of the module to be created
            - parent_module_key (Query, optional): To create child module, provide this parameter with existing Module's Key
            - page (Query, optional): Pagination page number.
        Returns:
            Response: returns the result of type httpx.Response
        """
        params = {
            "projectKey": project_key,
            "moduleName": module_name,
            "parentKey": parent_module_key,
            "page": page,
        }
        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="post",
            end_point="module",
            params=clean_params,
        )

    # Create Test Cases - Exploratory Session Template
    def create_test_case_est(
        self,
        project_key: str,
        module_key: str,
        title: str,
        description: typing.Optional[str] = None,
        refrence: typing.Optional[str] = None,
        estimate: typing.Optional[str] = None,
        precondition: typing.Optional[str] = None,
        page: typing.Optional[int] = None,
    ) -> httpx.Response:
        """Create a new Test Cases (Exploratory Session Template) in your project.

        Args:
            - project_key (Query): Your ID / Project Key / Value under which the Module to be created
            - module_key (Query): Provide the section/module key for under which the test case should be created
            - title (Query): Title of the test case
            - description (Query, optional): Description of the test case
            - refrence (Query, optional): Reference of the test case
            - estimate (Query, optional): Estimate of the test case
            - precondition (Query, optional): Precondition of the test case
            - page (Query, optional): Pagination page number

        Returns:
            Response: returns the result of type httpx.Response
        """
        params = {
            "projectKey": project_key,
            "sectionKey": module_key,
            "caseTitle": title,
            "description": description,
            "refrence": refrence,
            "estimate": estimate,
            "precondition": precondition,
            "page": page,
        }
        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="post",
            end_point="testCase",
            params=clean_params,
        )

    # Create Test Cases - Test Case (Text) Template
    def create_test_case_text(
        self,
        project_key: str,
        module_key: str,
        title: str,
        steps: typing.Optional[str] = None,
        expected_result: typing.Optional[str] = None,
        description: typing.Optional[str] = None,
        refrence: typing.Optional[str] = None,
        estimate: typing.Optional[str] = None,
        precondition: typing.Optional[str] = None,
        page: typing.Optional[int] = None,
    ) -> httpx.Response:
        """Create a new Test Cases (Test Case (Text) Template) in your project.

        Args:
            - project_key (Query): Your ID / Project Key / Value under which the Module to be created
            - module_key (Query): Provide the section/module key for under which the test case should be created
            - title (Query): Title of the test case
            - steps (Query, optional): Steps of the test case
            - expected_result (Query, optional): Expected Result of the test case
            - description (Query, optional): Description of the test case
            - refrence (Query, optional): Reference of the test case
            - estimate (Query, optional): Estimate of the test case
            - precondition (Query, optional): Precondition of the test case
            - page (Query, optional): Pagination page number

        Returns:
            Response: returns the result of type httpx.Response
        """
        params = {
            "projectKey": project_key,
            "sectionKey": module_key,
            "caseTitle": title,
            "steps": steps,
            "expected_result": expected_result,
            "description": description,
            "reference": refrence,
            "estimate": estimate,
            "precondition": precondition,
            "page": page,
        }
        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="post",
            end_point="testCase/text",
            params=clean_params,
        )

    # Create Test Cases - BDD Template (Feature Script)
    def create_test_case_bdd(
        self,
        project_key: str,
        module_key: str,
        title: str,
        feature_script: typing.Optional[str] = None,
        description: typing.Optional[str] = None,
        refrence: typing.Optional[str] = None,
        estimate: typing.Optional[str] = None,
        precondition: typing.Optional[str] = None,
        page: typing.Optional[int] = None,
    ) -> httpx.Response:
        """Create a new Test Cases (BDD Template (Feature Script)) in your project.

        Args:
            - project_key (Query): Your ID / Project Key / Value under which the Module to be created
            - module_key (Query): Provide the section/module key for under which the test case should be created
            - title (Query): Title of the test case
            - feature_script (Query, optional): Feature Script - Example:
                        Scenario 1: User successfully creates a LinkedIn Account GIVEN John is on the LinkedIn Registration page WHEN he enters all required registration fields THEN a LinkedIn account is created
            - description (Query, optional): Description of the test case
            - refrence (Query, optional): Reference of the test case
            - estimate (Query, optional): Estimate of the test case
            - precondition (Query, optional): Precondition of the test case
            - page (Query, optional): Pagination page number

        Returns:
            Response: returns the result of type httpx.Response
        """
        params = {
            "projectKey": project_key,
            "sectionKey": module_key,
            "caseTitle": title,
            "feature_script": feature_script,
            "description": description,
            "reference": refrence,
            "estimate": estimate,
            "precondition": precondition,
            "page": page,
        }
        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="post",
            end_point="testCase/bdd",
            params=clean_params,
        )
