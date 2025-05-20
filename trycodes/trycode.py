"""
Upload files to QATouch using httpx
This script demonstrates how to upload files to QATouch using the httpx library.
"""

import json
import os
import typing
import urllib

from httpx import AsyncClient, Response

from pyqatouch.qatouch import QATouch

DIR_PATH = f"{os.path.dirname(os.path.realpath(__file__))}/.."


def print_response(response: Response) -> None:
    """
    Print the HTTP request and response details.
    Args:
        response (Response): The HTTP response object.
    """
    req = response.request

    # Log the full request
    print("\n==== HTTP REQUEST ====")
    print(f"URL: {urllib.parse.unquote(str(req.url))}")
    print(f"Method: {req.method}")
    print(f"Headers: {req.headers}")
    print("======================")

    # Log the response
    print("\n==== HTTP RESPONSE ====")
    print(f"Status Code: {response.status_code}")
    print(f"Headers: {response.headers}")
    try:
        print(f"Body: {json.dumps(json.loads(response.text), indent=4)}")
    except json.JSONDecodeError:
        print(f"Body: {response.text}")
    print("======================")


# Define your variables
PROJECT_KEY = "JLGp"  # Your project key
TEST_RUN_KEY = "vw8Ml"
RESULT_KEY = "qzM143"
DOMAIN = str(os.environ.get("QATOUCH_DOMAIN"))
API_TOKEN = str(os.environ.get("QATOUCH_API_TOKEN"))
STATUS = "PASSED"
COMMENTS = "Comment by QATouch"
TIME_SPENT = "00:00:30"

# List of file paths to upload
file_paths: typing.List[str] = [
    f"{DIR_PATH}/test.pdf",  # Replace with your actual file paths
    f"{DIR_PATH}/test.jpg",  # Replace with your actual file paths
]

# API endpoint
URL = (
    "https://api.qatouch.com/api/v1/testRunResults/add/results"
    f"?status={urllib.parse.quote_plus(STATUS)}"
    f"&project={urllib.parse.quote_plus(PROJECT_KEY)}"
    f"&test_run={urllib.parse.quote_plus(TEST_RUN_KEY)}"
    f"&run_result[]={urllib.parse.quote_plus(RESULT_KEY)}"
    f"&comments={urllib.parse.quote_plus(COMMENTS)}"
    f"&time_spent={urllib.parse.quote_plus(TIME_SPENT)}"
)

# Define headers with API token and domain
headers = {
    "api-token": API_TOKEN,
    "domain": DOMAIN,
}


""" Testing
"""


# Function to upload files using httpx
async def upload_files() -> None:
    """
    Upload files to QATouch using httpx.
    This function prepares the files for upload, makes a POST request to the QATouch API,
    """
    files: typing.List[typing.Tuple[str, typing.Tuple[str, typing.IO[bytes]]]] = []
    async with AsyncClient() as client:
        # Prepare the files for upload
        files = []
        for file_path in file_paths:
            # Use a context manager to open the file and add it to the files list
            file_name = file_path.rsplit("/", maxsplit=1)[-1]
            files.append(
                ("file[]", (file_name, open(file_path, "rb")))
            )  # Open files in binary mode

        try:
            # Make the POST request with files
            response = await client.post(URL, headers=headers, files=files)

            # Check the response
            print(f"Response Code: {response.status_code}")
            try:
                print("Response JSON:", response.json())  # Print response as JSON
            except ValueError:
                print("Response Text:", response.text)  # Print raw response if not JSON
        finally:
            # Close all opened files
            for _, file_tuple in files:

                file_tuple[1].close()  # Close the file stream


# Run the upload_files function
if __name__ == "__main__":
    # asyncio.run(upload_files())
    with QATouch(
        domain=str(os.environ.get("QATOUCH_DOMAIN")),
        api_token=str(os.environ.get("QATOUCH_API_TOKEN")),
    ) as qatouch:
        print("======================")
        res = qatouch.workspaces.get_list()
        print("Workspaces: ", res.json())

        print("======================")
        res = qatouch.projects.get_list()
        print("Projects: ", res.json())

        print("======================")
        res = qatouch.testruns.add_results(
            project_key=PROJECT_KEY,
            status=STATUS,
            testrun_key=TEST_RUN_KEY,
            run_results=[RESULT_KEY],
            files_paths=file_paths,
            comments=COMMENTS,
            time_spent=TIME_SPENT,
        )
        print_response(res)
