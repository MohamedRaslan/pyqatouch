import asyncio
import json
import typing
import urllib
import os

dir_path = f"{os.path.dirname(os.path.realpath(__file__))}/.."

import httpx
from httpx import Response

from pyqatouch.qatouch import QATouch


def print_response(res: Response) -> None:
    req = res.request

    # Log the full request
    print("\n==== HTTP REQUEST ====")
    print(f"URL: {urllib.parse.unquote(str(req.url))}")
    print(f"Method: {req.method}")
    print(f"Headers: {req.headers}")
    print("======================")

    # Log the response
    print("\n==== HTTP RESPONSE ====")
    print(f"Status Code: {res.status_code}")
    print(f"Headers: {res.headers}")
    try:
        print(f"Body: {json.dumps(json.loads(res.text), indent=4)}")
    except Exception:
        print(f"Body: {res.text}")
    print("======================")


# Define your variables
projectKey = "JLGp"  # Your project key
testRunKey = "vw8Ml"
resultKey = "qzM143"
domain = str(os.environ.get("QATOUCH_DOMAIN"))
api_token = str(os.environ.get("QATOUCH_API_TOKEN"))
status = "PASSED"
comments = "Comment by QATouch"
timeSpent = "00:00:30"
# List of file paths to upload
file_paths: typing.List[str] = [
    f"{dir_path}/test.pdf",  # Replace with your actual file paths
    f"{dir_path}/test.jpg",  # Replace with your actual file paths
]

# API endpoint
url = f"https://api.qatouch.com/api/v1/testRunResults/add/results?status={status}&project={projectKey}&test_run={testRunKey}&run_result[]={resultKey}&comments={comments}&time_spent={timeSpent}"

# Define headers with API token and domain
headers = {
    "api-token": api_token,
    "domain": domain,
}


""" Testing
"""


# Function to upload files using httpx
async def upload_files() -> None:
    files = []
    async with httpx.AsyncClient() as client:
        # Prepare the files for upload
        files = []
        for file_path in file_paths:
            # Use a context manager to open the file and add it to the files list
            file_name = file_path.split("/")[-1]
            files.append(
                ("file[]", (file_name, open(file_path, "rb")))
            )  # Open files in binary mode

        try:
            # Make the POST request with files
            response = await client.post(url, headers=headers, files=files)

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
        """
        res = qatouch.testruns.add_results(
            project_key=projectKey,
            status=status,
            testrun_key=testRunKey,
            run_results=[resultKey],
            files_paths=file_paths,
            comments=comments,
            time_spent=timeSpent,
        )
        print_response(res)
        """
        print("======================")
        res = qatouch.projects.get_list()
        print("Projects: ", res.json())
        # print_response(res)
        print("======================")
        res = qatouch.workspaces.get_list()
        print("Workspaces: ", res.json())
        print("======================")
        res = qatouch.testruns.add_results(
            project_key=projectKey,
            status=status,
            testrun_key=testRunKey,
            run_results=[resultKey],
            files_paths=file_paths,
            comments=comments,
            time_spent=timeSpent,
        )
        print_response(res)
        # qatouch.projects._delete_project("ssssssssfsf", archive=True)
        # res = qatouch.projects.create_new_project("pyqtouch project 1")
        # res = qatouch.projects.get_project_summary(project_key="K92n")
        # res = qatouch.projects.get_list()
        # projectKey = "9qpr"
        # res = qatouch.defects.get_count(projectKey)
        # print_response(res)
        # res = qatouch.defects.get_list(projectKey)
        # print_response(res)
        # print_response(res.json())
