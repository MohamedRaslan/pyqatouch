import os
from typing import BinaryIO, Iterator, List, Sequence, Tuple, Union

import httpx
from httpx import SyncByteStream
from rich.progress import Progress, TaskID


class ProgressBarStream(httpx.SyncByteStream):
    """
    A wrapper around a binary file object to add a progress bar during uploads using rich.progress.
    """

    def __init__(
        self, file: BinaryIO, total_size: int, progress: Progress, task_id: TaskID
    ) -> None:
        """
        Args:
            file (BinaryIO): The binary file object to upload.
            total_size (int): The total size of the file in bytes.
            progress (Progress): The rich Progress instance to update.
            task_id (TaskID): The task ID for tracking progress.
        """
        self.file = file
        self.total_size = total_size
        self.progress = progress
        self.task_id = task_id

    def __iter__(self) -> Iterator[bytes]:
        """
        Iterates over chunks of the file, updating the progress bar.

        Yields:
            bytes: A chunk of the file.
        """
        while chunk := self.file.read(8192):  # 8 KB chunks
            self.progress.update(self.task_id, advance=len(chunk))
            yield chunk

    def read(self, size: int = -1) -> bytes:
        """
        Reads a chunk of the file and updates the progress bar.

        Args:
            size (int): Number of bytes to read. Defaults to -1 (read all).

        Returns:
            bytes: The read chunk of the file.
        """
        chunk = self.file.read(size)
        if chunk:
            self.progress.update(self.task_id, advance=len(chunk))
        return chunk

    def close(self) -> None:
        """
        Closes the file. Progress bar is managed externally.
        """
        self.file.close()


def _append_progress_files(
    files_paths: Sequence[Union[str, os.PathLike]],
    progress: Progress,
) -> List[Tuple[str, Tuple[str, SyncByteStream, str]]]:
    """
    Wrap files in a ProgressBarStream and prepare them for upload.

    Args:
        files_paths (Sequence[Union[str, os.PathLike]]): List of file paths to upload.
        progress (Progress): Rich Progress instance for showing upload progress.

    Returns:
        List[Tuple[str, Tuple[str, SyncByteStream, str]]]: List of files prepared for upload.
    """
    files: List[Tuple[str, Tuple[str, SyncByteStream, str]]] = []
    tasks = {}

    # Add tasks to the progress bar for each file
    for file_path in files_paths:
        file_path = os.fspath(file_path)  # Convert PathLike to string if necessary
        if not os.path.isfile(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        file_size = os.path.getsize(file_path)
        file_name = os.path.basename(file_path)

        # Add task to the progress bar
        task_id = progress.add_task(
            description=f"Uploading {file_name}",
            total=file_size,
            filename=file_name,
        )
        tasks[file_path] = task_id

        # Open the file and wrap it in a ProgressBarStream
        file = open(file_path, "rb")
        stream = ProgressBarStream(file, file_size, progress, task_id)
        files.append(("file[]", (file_name, stream, "application/octet-stream")))

    return files
