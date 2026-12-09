"""Attachments: the evidence people hang off a result or a defect.

QA Touch's public API takes files as multipart ``file[]`` on two endpoints
only: ``POST /testRunResults/add/results`` (run results) and ``POST /defects``
(defects). The reference lists nothing that lists, downloads or deletes an
attachment, and nothing that attaches a file to a test case, so this section
does what the API really allows:

* :meth:`Attachments.upload_to_result` and :meth:`Attachments.upload_to_defect`
  upload files;
* :meth:`Attachments.upload_to_case` raises with the reason, so a caller finds
  out here rather than halfway through a flow;
* :meth:`Attachments.find` pulls attachment references out of any payload the
  API returns, and :meth:`Attachments.download` fetches one of them.

``download`` sends the ``domain`` and ``api-token`` headers only to the QA
Touch host itself, never to a third party a payload happens to link to.

```python
with QATouch() as qatouch:
    qatouch.attachments.upload_to_result("DEMO", "vw8Ml", ["r1"], "failed", ["shot.png"])
    for attachment in qatouch.attachments.list_for_run("DEMO", "vw8Ml"):
        print(attachment.name, attachment.url)
```
"""

from __future__ import annotations

import os
import pathlib
import re
import typing
import urllib.parse
from collections.abc import Mapping
from dataclasses import dataclass

import httpx

from pyqatouch.exceptions import QATouchAPIError, QATouchValidationError
from pyqatouch.models import Record
from pyqatouch.sections.base import BaseSection

#: Payload keys that hold attachments, and the keys inside one.
ATTACHMENT_KEYS = (
    "attachments",
    "attachment",
    "files",
    "file",
    "uploaded_files",
    "uploadedFiles",
    "screenshots",
    "screenshot",
    "evidence",
)
URL_KEYS = (
    "url",
    "file_url",
    "fileUrl",
    "download_url",
    "downloadUrl",
    "link",
    "path",
    "file_path",
    "filePath",
    "file",
    "src",
)
NAME_KEYS = (
    "name",
    "file_name",
    "fileName",
    "filename",
    "original_name",
    "originalName",
    "title",
)
SIZE_KEYS = ("size", "file_size", "fileSize", "bytes")

_UNSAFE = re.compile(r"[^A-Za-z0-9._-]+")
_READ_CHUNK = 64 * 1024


@dataclass(frozen=True)
class Attachment:
    """One file reference found in a QA Touch payload."""

    name: str
    url: str | None = None
    size: int | None = None
    source: str | None = None

    def to_dict(self) -> dict[str, typing.Any]:
        return {"name": self.name, "url": self.url, "size": self.size, "source": self.source}


def _looks_like_url(value: str) -> bool:
    return value.startswith(("http://", "https://", "/"))


def _from_mapping(
    mapping: typing.Mapping[str, typing.Any], source: str | None
) -> Attachment | None:
    url = next((str(mapping[key]) for key in URL_KEYS if mapping.get(key)), None)
    name = next((str(mapping[key]) for key in NAME_KEYS if mapping.get(key)), None)
    if name is None and url:
        name = os.path.basename(urllib.parse.urlparse(url).path) or url
    if name is None and url is None:
        return None
    size: int | None = None
    for key in SIZE_KEYS:
        raw = mapping.get(key)
        if isinstance(raw, int) and not isinstance(raw, bool):
            size = raw
            break
        if isinstance(raw, str) and raw.isdigit():
            size = int(raw)
            break
    return Attachment(name=name or "attachment", url=url, size=size, source=source)


def _from_value(value: typing.Any, source: str | None) -> list[Attachment]:
    if value in (None, ""):
        return []
    if isinstance(value, str):
        if _looks_like_url(value):
            name = os.path.basename(urllib.parse.urlparse(value).path) or value
            return [Attachment(name=name, url=value, source=source)]
        return [Attachment(name=value, source=source)]
    if isinstance(value, Mapping):
        single = _from_mapping(value, source)
        return [single] if single else []
    if isinstance(value, (list, tuple, set)):
        collected: list[Attachment] = []
        for item in value:
            collected.extend(_from_value(item, source))
        return collected
    return []


def find_attachments(
    payload: typing.Any,
    *,
    source: str | None = None,
) -> list[Attachment]:
    """Every attachment reference in a payload, however deeply it is nested.

    Only keys named in :data:`ATTACHMENT_KEYS` are read, so an unrelated
    ``url`` field on a project or a user is not mistaken for a file.
    """
    found: list[Attachment] = []

    def walk(node: typing.Any) -> None:
        if isinstance(node, Mapping):
            for key, value in node.items():
                if str(key) in ATTACHMENT_KEYS:
                    found.extend(_from_value(value, source))
                else:
                    walk(value)
        elif isinstance(node, (list, tuple)):
            for item in node:
                walk(item)

    walk(payload)
    return found


class Attachments(BaseSection):
    """Uploads the API supports, plus listing and downloading what it returns."""

    name = "attachments"

    # -- uploads --------------------------------------------------------
    def upload_to_result(
        self,
        project_key: str,
        testrun_key: str,
        run_results: typing.Sequence[str],
        status: str | int,
        files: typing.Sequence[str],
        *,
        comments: str | None = None,
        time_spent: str | None = None,
    ) -> Record:
        """Attach files to one or more run results while setting their status.

        This is ``POST /testRunResults/add/results``: QA Touch has no endpoint
        that adds a file to a result without also setting its status.
        """
        paths = self.check_files(files)
        if not run_results:
            raise QATouchValidationError("at least one run result key is required")
        return self._qatouch.results.add_results(
            project_key,
            status,
            testrun_key,
            list(run_results),
            files_paths=paths,
            comments=comments,
            time_spent=time_spent,
        )

    def upload_to_defect(
        self,
        project_key: str,
        priority: str,
        issue_summary: str,
        files: typing.Sequence[str],
    ) -> Record:
        """File a defect with screenshots attached (``POST /defects``)."""
        paths = self.check_files(files)
        return self._qatouch.defects.create(project_key, priority, issue_summary, files_paths=paths)

    def upload_to_case(
        self,
        project_key: str,
        case_key: str,
        files: typing.Sequence[str],
    ) -> typing.NoReturn:
        """Not available: the QA Touch API has no endpoint for it.

        Raises:
            QATouchValidationError: always, naming the two endpoints that do
                take files, so the caller can pick one instead of retrying.
        """
        raise QATouchValidationError(
            "the QA Touch API has no endpoint that attaches a file to a test case "
            f"({project_key}/{case_key}); it takes files on POST /testRunResults/add/results "
            "and POST /defects only, see https://doc.qatouch.com/"
        )

    # -- reading --------------------------------------------------------
    def list_for_run(
        self,
        project_key: str,
        testrun_key: str,
        *,
        max_pages: int | None = None,
    ) -> list[Attachment]:
        """Every attachment the results of a run carry.

        The API does not list attachments itself, so this reads the run's
        results and collects the references they hold. An empty list means the
        results carry none, not that the request failed.
        """
        found: list[Attachment] = []
        for result in self._qatouch.testruns.iter_results(
            project_key, testrun_key, max_pages=max_pages
        ):
            found.extend(find_attachments(result, source=f"run {testrun_key}"))
        return found

    def download(
        self,
        url: str,
        destination: str | os.PathLike[str] | None = None,
        *,
        filename: str | None = None,
        max_bytes: int | None = None,
    ) -> pathlib.Path:
        """Fetch one attachment to ``destination`` (a directory) and return its path.

        The domain headers go only to this client's own host or to
        ``qatouch.com``, so a link in a payload cannot be used to collect the
        api-token.
        """
        parsed = urllib.parse.urlparse(str(url))
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise QATouchValidationError(
                f"cannot download {url!r}: only http(s) URLs are supported"
            )

        directory = pathlib.Path(os.fspath(destination or "."))
        directory.mkdir(parents=True, exist_ok=True)
        headers = self._headers_for(parsed.netloc)

        with (
            httpx.Client(
                timeout=self._qatouch.timeout, follow_redirects=True, headers=headers
            ) as http,
            http.stream("GET", str(url)) as response,
        ):
            if response.status_code >= 400:
                raise QATouchAPIError(
                    "could not download the attachment",
                    status_code=response.status_code,
                    method="GET",
                    url=str(url),
                )
            name = filename or _disposition_name(response) or _name_from_path(parsed.path)
            path = _free_path(directory, name)
            written = 0
            with open(path, "wb") as handle:
                for chunk in response.iter_bytes(_READ_CHUNK):
                    written += len(chunk)
                    if max_bytes is not None and written > max_bytes:
                        handle.close()
                        path.unlink(missing_ok=True)
                        raise QATouchValidationError(
                            f"the attachment is larger than the {max_bytes} byte limit"
                        )
                    handle.write(chunk)
        self.logger.info("downloaded %s to %s", url, path)
        return path

    def download_all(
        self,
        attachments: typing.Iterable[Attachment],
        destination: str | os.PathLike[str] | None = None,
    ) -> list[pathlib.Path]:
        """Download every attachment that has a URL, skipping the ones that do not."""
        written: list[pathlib.Path] = []
        for attachment in attachments:
            if not attachment.url:
                self.logger.debug("skipping %s: no URL to download", attachment.name)
                continue
            written.append(self.download(attachment.url, destination, filename=attachment.name))
        return written

    # -- helpers --------------------------------------------------------
    @staticmethod
    def check_files(files: typing.Sequence[str] | None) -> list[str]:
        """Reject a missing or empty file before a request is sent."""
        paths = [os.fspath(path) for path in (files or ())]
        if not paths:
            raise QATouchValidationError("at least one file is required")
        for path in paths:
            if not os.path.isfile(path):
                raise QATouchValidationError(f"no such file: {path}")
            if os.path.getsize(path) == 0:
                raise QATouchValidationError(f"refusing to upload an empty file: {path}")
        return paths

    def _headers_for(self, netloc: str) -> dict[str, str]:
        if self._is_own_host(netloc):
            return dict(self._qatouch.auth_headers)
        return {"accept": "*/*", "user-agent": self._qatouch.auth_headers["user-agent"]}

    def _is_own_host(self, netloc: str) -> bool:
        """Whether a URL is on this client's own host, or on qatouch.com itself."""
        host_port = netloc.rsplit("@", 1)[-1].lower()
        host = host_port.split(":")[0]
        own = urllib.parse.urlparse(self._qatouch.base_url).netloc.lower()
        if host_port == own:
            return True
        return host == "qatouch.com" or host.endswith(".qatouch.com")


def _disposition_name(response: httpx.Response) -> str | None:
    """The filename from ``Content-Disposition``, if the server sent one."""
    header = response.headers.get("content-disposition", "")
    for part in header.split(";"):
        key, _, value = part.strip().partition("=")
        if key.lower() in {"filename", "filename*"}:
            name = value.strip().strip('"')
            if name.lower().startswith("utf-8''"):
                name = urllib.parse.unquote(name[7:])
            name = os.path.basename(name)
            if name:
                return name
    return None


def _name_from_path(path: str) -> str:
    name = os.path.basename(urllib.parse.unquote(path))
    return name or "attachment"


def _safe_name(name: str) -> str:
    cleaned = _UNSAFE.sub("_", os.path.basename(name)).strip("._")
    return cleaned or "attachment"


def _free_path(directory: pathlib.Path, name: str) -> pathlib.Path:
    """A path in ``directory`` that does not overwrite an existing file."""
    candidate = directory / _safe_name(name)
    stem, suffix = candidate.stem, candidate.suffix
    index = 1
    while candidate.exists():
        candidate = directory / f"{stem}-{index}{suffix}"
        index += 1
    return candidate


__all__ = ["ATTACHMENT_KEYS", "Attachment", "Attachments", "find_attachments"]
