import asyncio
import os

import httpx

# Define your variables
projectKey = "JLGp"  # Your project key
testRunKey = "vw8Ml"
resultKey = "dyXxdd"
domain = str(os.environ.get("QATOUCH_DOMAIN"))
api_token = str(os.environ.get("QATOUCH_API_TOKEN"))
status = "PASSED"
comments = "Comment by QATouch"
timeSpent = "00:00:30"
# List of file paths to upload
file_paths = [
    "D:/MohamedRaslan/pyqatouch/test.pdf",  # Replace with your actual file paths
    "D:/MohamedRaslan/pyqatouch/test.jpg",  # Replace with your actual file paths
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
    asyncio.run(upload_files())
