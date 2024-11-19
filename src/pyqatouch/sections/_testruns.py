# pylint: disable=missing-module-docstring

import json
import os
import typing

import httpx
from tqdm import tqdm

from ._base import QABase


# TODO
class TestRuns(QABase):
    """Deals with QA Touch test runs

    Returns:
        TestRuns: object with all the available functionality related to test runs
    """

    # List Test Runs
    # List Test Runs with filters
    def get_list(
        self,
        project_key: str,
        name: typing.Optional[str] = None,
        page: typing.Optional[int] = None,
    ) -> httpx.Response:
        """Provides the list of Test Runs available for the project and can be flittered by the name of Test Runs.

        Args:
            - project_key (Path): Your ID / Project Key / Value
            - name (str, optional):	To get test run based on the provided name
            - page (int, optional):  Pagination page number

        Returns:
            Response: returns the QA touch response of type httpx.Response
        """
        params = {"name": name, "page": page}

        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="get", end_point=f"getAllTestRuns/{project_key}", params=clean_params
        )

    # Count Test Runs
    def get_count(
        self,
        project_key: str,
    ) -> httpx.Response:
        """Count of the total Test Runs available for the project.

        Args:
            - project_key (Path): Your ID / Project Key / Value

        Returns:
            Response: returns the result of type httpx.Response
        """

        return self._request(method="get", end_point=f"count/allTestRuns/{project_key}")

    # List Test Runs detail
    def get_test_runs_detail(
        self,
        project_key: str,
        testrun_key: str,
        page: typing.Optional[int] = None,
    ) -> httpx.Response:
        """Test Run detail.

        Args:
            - project_key (Path): Your ID / Project Key / Value
            - testrun_key (Path): Your test run key
            - page (Query, optional): Pagination page number.

        Returns:
            Response: returns the result of type httpx.Response
        """
        params = {"page": page}
        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="get",
            end_point=f"getTestRundetails/{project_key}/{testrun_key}",
            params=clean_params,
        )

    # List Test Run Results
    def get_results_list(
        self,
        project_key: str,
        testrun_key: str,
        page: typing.Optional[int] = None,
    ) -> httpx.Response:
        """Provides the list of Test Runs Results available for a Test Run.

        Args:
            - project_key (Path): Your ID / Project Key / Value
            - testrun_key (Path): Your test run key
            - page (int, optional):  Pagination page number

        Returns:
            Response: returns the QA touch response of type httpx.Response
        """
        params = {"page": page}

        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="get",
            end_point=f"testRunResults/{project_key}/{testrun_key}",
            params=clean_params,
        )

    # Test Runs & Results mapped with the Test case API
    def get_list_for_case(
        self,
        case_id: str,
        page: typing.Optional[int] = None,
    ) -> httpx.Response:
        """Provides the list of Test Runs Results mapped with test cases.

        Args:
            - case_id (Path): Your case id
            - page (int, optional):  Pagination page number

        Returns:
            Response: returns the QA touch response of type httpx.Response
        """
        params = {"page": page}

        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="get",
            end_point=f"getTestRunlist/{case_id}",
            params=clean_params,
        )

    # List Test Run Results for Release
    def get_list_for_release(
        self,
        project_key: str,
        release_key: str,
        testrun_status: typing.Optional[str] = None,
        page: typing.Optional[int] = None,
    ) -> httpx.Response:
        """Provides the list of Test Run Results available for a particular release, can be filter by status
        of the test run result

        Args:
            - project_key (Path): Your ID / Project Key / Value
            - release_key (Path): Your release key
            - testrun_status (str, optional): To get test run results based on the status provided
            - page (int, optional):  Pagination page number

        Returns:
            Response: returns the QA touch response of type httpx.Response
        """
        params = {"status": testrun_status, "page": page}

        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="get",
            end_point=f"testRunResults/{project_key}/{release_key}",
            params=clean_params,
        )

    # List Test Run Results History
    def get_result_history(
        self,
        project_key: str,
        testrun_key: str,
        result_key: str,
        page: typing.Optional[int] = None,
    ) -> httpx.Response:
        """Provides the list of History(s) available of Test Runs Results.

        Args:
            - project_key (Path): Your ID / Project Key / Value
            - testrun_key (Path): Your test run key
            - result_key (Path): Your test result key
            - page (int, optional):  Pagination page number

        Returns:
            Response: returns the QA touch response of type httpx.Response
        """
        params = {"page": page}

        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="get",
            end_point=f"testRunResults/history/{project_key}/{testrun_key}/{result_key}",
            params=clean_params,
        )

    # List Statuses for Test Run
    def get_available_statuses(self) -> httpx.Response:
        """Provides the list of available statuses for Test Runs.

        Returns:
            Response: returns the QA touch response of type httpx.Response

        """
        return self._request(method="get", end_point="testRuns/getAvailableStatuses")

    # List all available Users for Testing
    def get_available_testers(
        self,
        project_key: str,
    ) -> httpx.Response:
        """Provides the list of Users in the project available for Testing.

        Args:
            - project_key (Path): Your ID / Project Key / Value

        Returns:
            Response: returns the QA touch response of type httpx.Response
        """
        return self._request(method="get", end_point=f"testRun/availableUsers/{project_key}")

    # Provides the list of steps in the Test Cases & Test Run Cases.
    def get_case_steps(
        self,
        case_id: str,
        page: typing.Optional[int] = None,
    ) -> httpx.Response:
        """Provides the list of History(s) available of Test Runs Results.

        Args:
            - case_id (Path): Case key for the step listing
            - page (int, optional):  Pagination page number

        Returns:
            Response: returns the QA touch response of type httpx.Response
        """
        params = {"page": page}

        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="get",
            end_point=f"getTestCasesSteps/{case_id}",
            params=clean_params,
        )

    # Update Test Run Status
    def update_status(
        self,
        status: str,
        project_key: str,
        testrun_key: str,
        result_key: str,
        comments: typing.Optional[str] = None,
    ) -> httpx.Response:
        """Update the status for the test run.

        Args:
            - status (str): Status to be updated.
            - project_key (str): Your ID / Project Key / Value
            - testrun_key (str): Your test run key
            - result_key (str): Your test result key
            - comments (str, optional): Comments for the result update

        Returns:
            Response: returns the QA touch response of type httpx.Response
        """
        params = {
            "status": status,
            "project": project_key,
            "test_run": testrun_key,
            "run_result": result_key,
            "comments": comments,
        }

        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="patch",
            end_point="testRunResults/status",
            params=clean_params,
        )

    # Bulk Update Status for test run
    def bulk_update_status(
        self,
        status: str,
        project_key: str,
        testrun_key: str,
    ) -> httpx.Response:
        """The test run's all test cases status will be updated at once.

        Args:
            - status (str): Status to be updated.
            - project_key (str): Your ID / Project Key / Value
            - testrun_key (str): Your test run key

        Returns:
            Response: returns the QA touch response of type httpx.Response
        """
        params = {
            "status": status,
            "project": project_key,
            "test_run": testrun_key,
        }

        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="patch",
            end_point="bulkupdate",
            params=clean_params,
        )

    # TODO https://www.python-httpx.org/advanced/#monitoring-upload-progress
    # Add Test Run Results - Comments and Attachment
    def add_results(
        self,
        project_key: str,
        status: str,
        testrun_key: str,
        run_results: typing.Sequence[str],
        files_paths: typing.Optional[typing.Sequence[typing.Union[str, os.PathLike]]] = None,
        comments: typing.Optional[str] = None,
        time_spent: typing.Optional[str] = None,
    ) -> httpx.Response:
        """Create a new Defect in your project with or without attachments.

        Args:
            - project_key (str): Your ID / Project Key / Value under which the Test Run to be created
            - status (str): Status to be updated.
            - testrun_key (str): Your test run key
            - run_results( array of str ): Array of test run results keys
            - files_paths (array of str or paths, optional): Array of the paths to the files you want to upload
            - comments (str, optional): Comment for the result
            - time_spent  (str, optional): Total time spent

        Returns:
            Response: returns the result of type httpx.Response
        """
        params = {
            "project": project_key,
            "status": status,
            "test_run": testrun_key,
            "run_result[]": run_results,
            "comments": comments,
            "time_spent ": time_spent,
        }

        clean_params = QABase._get_clean_params(params)

        files = []
        if files_paths:
            for file_path in files_paths:
                file_path = os.fspath(file_path)
                if not os.path.isfile(file_path):
                    raise FileNotFoundError(f"File not found: {file_path}")

                file_size = os.path.getsize(file_path)
                file_name = str(file_path).split("/")[-1]

                file = open(file_path, "rb")
                stream = ProgressBarStream(file, file_size, description=file_name)
                files.append(("file[]", (file_name, stream, "application/octet-stream")))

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
        return response

    # Create Test Run (specific test cases)
    def create_selective_test_cases(
        self,
        project_key: str,
        assign_to: str,
        release_key: str,
        title: str,
        case_ids: typing.List[str],
        tag: typing.Optional[str] = None,
    ) -> httpx.Response:
        """Create a new Defect in your project with or without attachments.

        Args:
            - project_key (str): Your ID / Project Key / Value under which the Test Run to be created
            - assign_to (str): User key to which the Test Run to be assigned
            - release_key (str): Provide the Release key to be assigned to Test Run
            - title (str): Title of the Test Run
            - case_ids ( array of str ): Array of case ids in which test run needs to be created
            - tag (str, optional): Tag name which is grouped for the test cases

        Returns:
            Response: returns the result of type httpx.Response
        """
        params = {
            "projectKey": project_key,
            "assignTo": assign_to,
            "milestoneKey": release_key,
            "testRun": title,
            "caseId[]": case_ids,
            "tags": tag,
        }

        clean_params = QABase._get_clean_params(params)

        return self._request(method="post", end_point="testRun/specific", params=clean_params)

    # Update the status for steps in the Test Run
    def update_steps_status(
        self,
        status: str,
        project_key: str,
        testrun_key: str,
        result_step_keys: typing.List[str],
        comments: typing.Optional[str] = None,
    ) -> httpx.Response:
        """Update the status for steps in the Test Run.

        Args:
            - status (str): Status to be updated.
            - project_key (str): Your ID / Project Key / Value
            - testrun_key (str): Your test run key
            - result_step_keys (array of str): Array of steps result key
            - comments (str, optional): Comments for the result update

        Returns:
            Response: returns the QA touch response of type httpx.Response
        """
        params = {
            "status": status,
            "project": project_key,
            "test_run": testrun_key,
            "result_step": result_step_keys,
            "comments": comments,
        }

        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="patch",
            end_point="testRunResults/steps/status",
            params=clean_params,
        )

    # Create Test Run (Specific Module & Automation)
    def create_selective_modules(
        self,
        project_key: str,
        assign_to: str,
        release_key: str,
        title: str,
        modules_keys: typing.List[str],
        mode: typing.Optional[typing.Literal["Automation", "Manual"]] = None,
    ) -> httpx.Response:
        """Create a new Defect in your project with or without attachments.

        Args:
            - project_key (str): Your ID / Project Key / Value under which the Test Run to be created
            - assign_to (str): User key to which the Test Run to be assigned
            - release_key (str): Provide the Release key to be assigned to Test Run
            - title (str): Title of the Test Run
            - case_ids ( array of str ): Array of case ids in which test run needs to be created
            - mode (str, optional): To list all test cases based on the provided mode which is one of ["Automation" , "Manual"].



        Returns:
            Response: returns the result of type httpx.Response
        """
        params = {
            "projectKey": project_key,
            "assignTo": assign_to,
            "milestoneKey": release_key,
            "testRun": title,
            "modulekey[]": modules_keys,
            "mode": mode,
        }

        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="post", end_point="testRun/specific/module/mode", params=clean_params
        )

    # Update the status of the Test Run Results - Multi Case Id
    def update_multi_status(
        self,
        project_key: str,
        testrun_key: str,
        result: typing.Dict,  # TODO handle be pydantic
    ) -> httpx.Response:
        """Update the status of the Test Run Results

        Args:
            - project_key (str): Your ID / Project Key / Value
            - testrun_key (str): Your test run key
            - result (JSON format): As an example {"0":{"case": "CASEKEY" , "status" : 2 },"1":{"case": "CASEKEY" , "status" : 2 }}

        Returns:
            Response: returns the QA touch response of type httpx.Response
        """
        params = {
            "project": project_key,
            "test_run": testrun_key,
            "cases": json.dumps(result),
        }

        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="post",
            end_point="runresult/updatestatus/multiple",
            params=clean_params,
        )

    # Update the status of the Test Run Results - Test Case Code (TR0029 -> 29 / TR0028 -> 28) (28 / 29) no need to add TR/TC code
    def update_multi_status_keyless(
        self,
        project_key: str,
        testrun_key: str,
        result: typing.Dict,  # TODO handle be pydantic
        comments: typing.Optional[str] = "Update by PyQatouch client",
    ) -> httpx.Response:
        """Update the status of the Test Run Results

        Args:
            - project_key (str): Your ID / Project Key / Value
            - testrun_key (str): Your test run key
            - result (JSON format): As an example {"0":{"case": "CASECODE NO NEED TO ADD TR" , "status" : 4 },"1":{"case": "CASECODE NO NEED TO ADD TR" , "status" : 4}}
            - comments (str, optional): Comments for the result update

        Returns:
            Response: returns the QA touch response of type httpx.Response
        """
        params = {
            "project": project_key,
            "test_run": testrun_key,
            "result": json.dumps(result),
            "comments": comments,
        }

        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="patch",
            end_point="testRunResults/status/multiple",
            params=clean_params,
        )

    # Update the status of the Test Run Results - Test Case Code (TR0029 -> 29 / TR0028 -> 28) (28 / 29) no need to add TR/TC code
    def update_trs_status(
        self,
        project_key: str,
        testrun_key: str,
        result: typing.Dict,  # TODO handle be pydantic
        comments: typing.Optional[str] = "Update by PyQatouch client",
    ) -> httpx.Response:
        """Update the status of the Test Run Results

        Args:
            - project_key (str): Your ID / Project Key / Value
            - testrun_key (str): Your test run key
            - result (JSON format): As an example {"0":{"case": "TR CASECODE" , "status" : 4 },"1":{"case": "TR CASECODE" , "status" : 4}}
            - comments (str, optional): Comments for the result update

        Returns:
            Response: returns the QA touch response of type httpx.Response
        """
        params = {
            "project": project_key,
            "test_run": testrun_key,
            "result": json.dumps(result),
            "comments": comments,
        }

        clean_params = QABase._get_clean_params(params)

        return self._request(
            method="post",
            end_point="testRunResults/testrun/code",
            params=clean_params,
        )


class ProgressBarStream(httpx.SyncByteStream):
    """
    A wrapper around a file object to add a progress bar during uploads.
    """

    def __init__(self, file: typing.IO, total_size: int, description: str = "Uploading"):
        self.file = file
        self.total_size = total_size
        self.progress = tqdm(total=total_size, unit="B", unit_scale=True, desc=description)

    def read(self, size: int) -> bytes:
        """
        Read a chunk of the file and update the progress bar.

        Args:
            size (int): The number of bytes to read.

        Returns:
            bytes: The read chunk of the file.
        """
        chunk = self.file.read(size)
        self.progress.update(len(chunk))
        return chunk

    def close(self) -> None:
        """
        Close the progress bar and the underlying file.
        """
        self.progress.close()
        self.file.close()
