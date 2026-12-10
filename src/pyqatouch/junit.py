"""Turn a JUnit XML report into QA Touch results.

CI already produces a JUnit report; QA Touch wants ``(case, status)`` pairs.
This module bridges the two, with three ways to say which QA Touch case a
test belongs to:

1. an explicit ``--map`` entry, keyed by ``classname::name`` or just ``name``;
2. a ``qatouch`` property on the test case, e.g.
   ``<property name="qatouch" value="TR0028"/>``;
3. a ``TR0028`` token in the test name or class name, e.g.
   ``test_checkout[TR0028]``.

Anything it cannot map is returned separately so the caller can fail loudly
instead of quietly dropping results.
"""

from __future__ import annotations

import os
import re
import typing
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

from pyqatouch.exceptions import QATouchValidationError

# A TR code may sit inside an identifier such as ``test_login_tr0012``, so the
# only guard is that it does not start in the middle of a word.
CASE_CODE_PATTERN = re.compile(r"(?<![A-Za-z])TR\d+", re.IGNORECASE)
BRACKET_PATTERN = re.compile(r"[\[(]\s*(TR\d+)\s*[\])]", re.IGNORECASE)

#: JUnit outcome -> QA Touch status.
DEFAULT_STATUS_MAP: dict[str, str] = {
    "passed": "passed",
    "failure": "failed",
    "error": "failed",
    "skipped": "blocked",
}


@dataclass
class JUnitCase:
    """One ``<testcase>`` from a JUnit report."""

    classname: str
    name: str
    status: str
    duration: float | None = None
    message: str | None = None
    case_code: str | None = None
    properties: dict[str, str] = field(default_factory=dict)

    @property
    def identifier(self) -> str:
        return f"{self.classname}::{self.name}" if self.classname else self.name


def _text(element: ET.Element | None) -> str | None:
    if element is None:
        return None
    message = element.get("message") or (element.text or "").strip()
    return message[:500] if message else None


def _properties(testcase: ET.Element) -> dict[str, str]:
    values: dict[str, str] = {}
    for prop in testcase.findall("./properties/property"):
        name = prop.get("name")
        if name:
            values[name] = prop.get("value", "")
    return values


def _outcome(testcase: ET.Element) -> str:
    for tag, outcome in (("failure", "failure"), ("error", "error"), ("skipped", "skipped")):
        if testcase.find(tag) is not None:
            return outcome
    return "passed"


def parse_junit(source: str | os.PathLike[str] | typing.IO[bytes]) -> list[JUnitCase]:
    """Read a JUnit XML file (or file object) into :class:`JUnitCase` objects."""
    try:
        if hasattr(source, "read"):
            tree = ET.parse(source)  # type: ignore[arg-type]
        else:
            path = os.fspath(source)
            if not os.path.exists(path):
                raise QATouchValidationError(f"no such JUnit report: {path}")
            tree = ET.parse(path)
    except ET.ParseError as exc:
        raise QATouchValidationError(f"cannot parse JUnit report: {exc}") from exc

    root = tree.getroot()
    cases: list[JUnitCase] = []
    for testcase in root.iter("testcase"):
        outcome = _outcome(testcase)
        failure = testcase.find("failure")
        if failure is None:
            failure = testcase.find("error")
        if failure is None:
            failure = testcase.find("skipped")
        duration: float | None = None
        raw_time = testcase.get("time")
        if raw_time:
            try:
                duration = float(raw_time)
            except ValueError:
                duration = None
        cases.append(
            JUnitCase(
                classname=testcase.get("classname", "") or "",
                name=testcase.get("name", "") or "",
                status=outcome,
                duration=duration,
                message=_text(failure),
                properties=_properties(testcase),
            )
        )
    return cases


def find_case_code(case: JUnitCase, mapping: typing.Mapping[str, str] | None = None) -> str | None:
    """Work out the QA Touch case code for one JUnit case."""
    if mapping:
        for key in (case.identifier, case.name, f"{case.classname}.{case.name}"):
            if key in mapping:
                return mapping[key]

    for prop_name in ("qatouch", "qatouch_case", "case_code", "tr"):
        if case.properties.get(prop_name):
            return case.properties[prop_name].strip()

    for haystack in (case.name, case.classname):
        bracket = BRACKET_PATTERN.search(haystack)
        if bracket:
            return bracket.group(1).upper()
        bare = CASE_CODE_PATTERN.search(haystack)
        if bare:
            return bare.group(0).upper()
    return None


def to_results(
    cases: typing.Iterable[JUnitCase],
    *,
    mapping: typing.Mapping[str, str] | None = None,
    status_map: typing.Mapping[str, str] | None = None,
) -> tuple[list[tuple[str, str]], list[JUnitCase]]:
    """Split parsed cases into ``(case_code, status)`` pairs and leftovers."""
    resolved_status = dict(DEFAULT_STATUS_MAP)
    if status_map:
        resolved_status.update(status_map)

    results: list[tuple[str, str]] = []
    unmatched: list[JUnitCase] = []
    for case in cases:
        code = find_case_code(case, mapping)
        if not code:
            unmatched.append(case)
            continue
        results.append((code, resolved_status.get(case.status, "failed")))
    return results, unmatched


def build_mapping(pairs: typing.Iterable[str]) -> dict[str, str]:
    """Parse ``--map`` values of the form ``test_name=TR0028``."""
    mapping: dict[str, str] = {}
    for raw in pairs:
        if "=" not in raw:
            raise QATouchValidationError(f"--map expects NAME=CASE_CODE, got {raw!r}")
        name, _, code = raw.partition("=")
        name = name.strip()
        code = code.strip()
        if not name or not code:
            raise QATouchValidationError(f"--map expects NAME=CASE_CODE, got {raw!r}")
        mapping[name] = code
    return mapping
