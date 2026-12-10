"""Export a QA Touch run as a JUnit XML report.

:mod:`pyqatouch.junit` reads a JUnit report and turns it into QA Touch
results; this module writes one, so a run can feed a CI dashboard, a pull
request comment or any tool that already speaks JUnit XML.

The report round-trips. Every exported test case is named after its case code
and carries a ``qatouch`` property, so ``qatouch junit push`` reads an exported
report back without a ``--map``.

```python
from pyqatouch import QATouch

with QATouch() as qatouch:
    summary = qatouch.flows.export_junit("DEMO", "vw8Ml", "reports/run-vw8Ml.xml")
    print(summary["tests"], summary["failures"])
```
"""

from __future__ import annotations

import os
import pathlib
import typing
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from pyqatouch.exceptions import QATouchValidationError
from pyqatouch.models import Record, as_record
from pyqatouch.statuses import canonical_name

#: QA Touch status -> the JUnit child element that carries it (``None`` is a pass).
STATUS_OUTCOMES: dict[str, str | None] = {
    "passed": None,
    "failed": "failure",
    "blocked": "skipped",
    "untested": "skipped",
    "retest": "skipped",
    "not applicable": "skipped",
    "in progress": "skipped",
}

#: Keys a run result may use for the case it belongs to, its title and its module.
CODE_KEYS = ("case_code", "code", "case_key", "case_id", "case", "TR", "tr")
TITLE_KEYS = ("case_title", "title", "case_name", "name", "description")
MODULE_KEYS = ("module_name", "module", "module_key", "section_name", "section")
STATUS_KEYS = ("status", "run_status", "case_status", "result_status")
TIME_KEYS = ("time_spent", "duration", "execution_time", "time")
COMMENT_KEYS = ("comments", "comment", "notes", "remarks")
RESULT_KEY_KEYS = ("result_key", "run_result_key", "runresult_key", "key", "id")


@dataclass
class ExportSummary:
    """What went into the report."""

    suites: int = 0
    tests: int = 0
    failures: int = 0
    errors: int = 0
    skipped: int = 0
    time: float = 0.0
    path: str | None = None

    def to_dict(self) -> dict[str, typing.Any]:
        return {
            "path": self.path,
            "suites": self.suites,
            "tests": self.tests,
            "failures": self.failures,
            "errors": self.errors,
            "skipped": self.skipped,
            "time": round(self.time, 3),
        }


def normalise_status(value: typing.Any) -> str:
    """Read any status spelling QA Touch uses as a canonical name."""
    if value in (None, ""):
        return "untested"
    try:
        return canonical_name(value)
    except QATouchValidationError:
        text = str(value).replace("_", " ").replace("-", " ").split()
        return " ".join(text).lower() or "untested"


def seconds(value: typing.Any) -> float:
    """``"00:01:30"``, ``"90"``, ``90`` and ``None`` all become seconds."""
    if value is None or isinstance(value, bool):
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text:
        return 0.0
    try:
        return float(text)
    except ValueError:
        pass
    parts = text.split(":")
    try:
        numbers = [float(part) for part in parts]
    except ValueError:
        return 0.0
    total = 0.0
    for number in numbers:
        total = total * 60 + number
    return total


def case_code(result: Record) -> str | None:
    """The QA Touch case code of a result, as ``TR0028`` where it can be."""
    raw = result.pick(*CODE_KEYS, default="")
    if raw in (None, ""):
        return None
    text = str(raw).strip()
    if text.upper().startswith("TR"):
        return text.upper()
    if text.isdigit():
        return f"TR{int(text):04d}"
    return text


def case_name(result: Record, code: str | None) -> str:
    """``TR0028 checkout with a saved card``, or the best name available."""
    title = str(result.pick(*TITLE_KEYS, default="") or "").strip()
    if code and title:
        return f"{code} {title}"
    return title or code or str(result.pick(*RESULT_KEY_KEYS, default="") or "unnamed case")


def _property(parent: ET.Element, name: str, value: str) -> None:
    ET.SubElement(parent, "property", name=name, value=value)


def _empty_counts() -> dict[str, float]:
    return {"tests": 0, "failures": 0, "errors": 0, "skipped": 0, "time": 0.0}


def build_report(
    results: typing.Iterable[typing.Any],
    *,
    suite_name: str = "QA Touch run",
    project_key: str | None = None,
    run_key: str | None = None,
    hostname: str = "qatouch",
) -> ET.ElementTree:
    """Build the JUnit document for a run's results.

    Results are grouped into one ``<testsuite>`` per module, which is what
    dashboards show as a row. Raises :class:`QATouchValidationError` when there
    is nothing to export: an empty report would read as a green run.
    """
    records = [as_record(result) for result in results]
    if not records:
        raise QATouchValidationError("no run results to export")

    root = ET.Element("testsuites", name=suite_name)
    if project_key:
        root.set("project", str(project_key))
    if run_key:
        root.set("run", str(run_key))

    suites: dict[str, ET.Element] = {}
    suite_counts: dict[str, dict[str, float]] = {}
    total = _empty_counts()

    for record in records:
        status = normalise_status(record.pick(*STATUS_KEYS))
        outcome = STATUS_OUTCOMES.get(status, "skipped")
        code = case_code(record)
        classname = str(record.pick(*MODULE_KEYS, default="") or "").strip() or suite_name
        suite = suites.get(classname)
        if suite is None:
            suite = ET.SubElement(root, "testsuite", name=classname, hostname=hostname)
            suites[classname] = suite
            suite_counts[classname] = _empty_counts()
        counts = suite_counts[classname]

        duration = seconds(record.pick(*TIME_KEYS))
        case = ET.SubElement(suite, "testcase", name=case_name(record, code), classname=classname)
        case.set("time", f"{duration:.3f}")
        result_key = record.pick(*RESULT_KEY_KEYS, default="")
        if result_key not in (None, ""):
            case.set("qatouch_result", str(result_key))

        properties = ET.SubElement(case, "properties")
        if code:
            _property(properties, "qatouch", code)
        _property(properties, "qatouch_status", status)
        if result_key not in (None, ""):
            _property(properties, "qatouch_result", str(result_key))

        comment = str(record.pick(*COMMENT_KEYS, default="") or "").strip()
        if outcome is not None:
            element = ET.SubElement(case, outcome)
            element.set("message", comment or f"{status} in QA Touch")
            if comment:
                element.text = comment
        elif comment:
            ET.SubElement(case, "system-out").text = comment

        counts["tests"] += 1
        counts["time"] += duration
        if outcome == "failure":
            counts["failures"] += 1
        elif outcome == "skipped":
            counts["skipped"] += 1
        elif outcome == "error":
            counts["errors"] += 1

    for name, suite in suites.items():
        for key, value in suite_counts[name].items():
            suite.set(key, f"{value:.3f}" if key == "time" else str(int(value)))
            if key in total:
                total[key] += value

    for key, value in total.items():
        root.set(key, f"{value:.3f}" if key == "time" else str(int(value)))
    return ET.ElementTree(root)


def serialise(tree: ET.ElementTree) -> str:
    """The XML document as text, indented, with its declaration."""
    ET.indent(tree, space="  ")
    root = tree.getroot()
    if root is None:  # pragma: no cover - build_report always sets a root
        raise QATouchValidationError("the report has no root element")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True).decode("utf-8")


def summarise(tree: ET.ElementTree) -> ExportSummary:
    """Read the counts back off a report, for a CLI line or a JSON result."""
    root = tree.getroot()
    if root is None:  # pragma: no cover - build_report always sets a root
        raise QATouchValidationError("the report has no root element")

    def number(key: str) -> float:
        try:
            return float(root.get(key, "0") or 0)
        except (TypeError, ValueError):  # pragma: no cover - we wrote them
            return 0.0

    return ExportSummary(
        suites=len(root.findall("testsuite")),
        tests=int(number("tests")),
        failures=int(number("failures")),
        errors=int(number("errors")),
        skipped=int(number("skipped")),
        time=number("time"),
    )


def to_xml(
    results: typing.Iterable[typing.Any],
    **kwargs: typing.Any,
) -> str:
    """The JUnit XML for a run's results, as a string."""
    return serialise(build_report(results, **kwargs))


def write_report(
    results: typing.Iterable[typing.Any],
    destination: str | os.PathLike[str],
    **kwargs: typing.Any,
) -> ExportSummary:
    """Write the JUnit XML to ``destination`` and report what it holds."""
    tree = build_report(results, **kwargs)
    path = pathlib.Path(os.fspath(destination))
    if str(path.parent) not in ("", "."):
        path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(serialise(tree), encoding="utf-8")
    summary = summarise(tree)
    summary.path = str(path)
    return summary


__all__ = [
    "STATUS_OUTCOMES",
    "ExportSummary",
    "build_report",
    "case_code",
    "case_name",
    "normalise_status",
    "seconds",
    "serialise",
    "summarise",
    "to_xml",
    "write_report",
]
