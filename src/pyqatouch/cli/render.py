"""Output helpers: rich tables for humans, JSON for machines."""

from __future__ import annotations

import json
import typing

from rich.console import Console
from rich.table import Table

from pyqatouch.models import Record

#: A column is ``(header, candidate keys)``; the first non-empty key wins.
Column = tuple[str, tuple[str, ...]]


def make_console(*, json_mode: bool, quiet: bool = False, no_color: bool = False) -> Console:
    """A console that stays quiet and colourless when asked."""
    return Console(
        no_color=no_color,
        quiet=quiet,
        highlight=False,
        soft_wrap=False,
        force_terminal=None if not json_mode else False,
    )


def _cell(record: Record, keys: tuple[str, ...]) -> str:
    value = record.pick(*keys, default="")
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, bool):
        return "yes" if value else "no"
    if value is None:
        return ""
    return str(value)


def to_plain(records: typing.Iterable[Record]) -> list[dict[str, typing.Any]]:
    return [dict(record) for record in records]


def emit_json(data: typing.Any, console: Console) -> None:
    console.print_json(json.dumps(data, ensure_ascii=False, default=str))


def emit_records(
    records: typing.Iterable[Record],
    columns: typing.Sequence[Column],
    console: Console,
    *,
    json_mode: bool,
    title: str | None = None,
    empty: str = "Nothing found.",
) -> None:
    """Print rows as a table, or as JSON when ``json_mode`` is set."""
    rows = list(records)
    if json_mode:
        emit_json(to_plain(rows), console)
        return
    if not rows:
        console.print(f"[dim]{empty}[/dim]")
        return

    table = Table(title=title, show_lines=False, header_style="bold", box=None, pad_edge=False)
    for header, _ in columns:
        table.add_column(header, overflow="fold")
    for record in rows:
        table.add_row(*[_cell(record, keys) for _, keys in columns])
    console.print(table)
    if not _QUIET:
        console.print(f"[dim]{len(rows)} row(s)[/dim]")


def emit_record(
    record: Record,
    console: Console,
    *,
    json_mode: bool,
    title: str | None = None,
) -> None:
    """Print one object as JSON or as a key/value table."""
    if json_mode:
        emit_json(dict(record), console)
        return
    if not record:
        console.print("[dim]Empty response.[/dim]")
        return
    table = Table(title=title, show_header=False, box=None, pad_edge=False)
    table.add_column("field", style="bold")
    table.add_column("value", overflow="fold")
    for key, value in record.items():
        if isinstance(value, (list, dict)):
            value = json.dumps(value, ensure_ascii=False)
        table.add_row(str(key), str(value))
    console.print(table)


def emit_value(
    value: typing.Any, console: Console, *, json_mode: bool, label: str = "value"
) -> None:
    """Print a scalar (a count, a rate) or a JSON blob."""
    if json_mode:
        emit_json(value if isinstance(value, (dict, list)) else {label: value}, console)
        return
    if isinstance(value, dict):
        emit_record(Record(value), console, json_mode=False)
        return
    console.print(f"{label}: [bold]{value}[/bold]")


def warn(console: Console, message: str) -> None:
    console.print(f"[yellow]![/yellow] {message}")


def success(console: Console, message: str) -> None:
    if not _QUIET:
        console.print(f"[green]OK[/green] {message}")


def failure(console: Console, message: str) -> None:
    console.print(f"[red]error[/red] {message}", highlight=False)


_QUIET = False


def set_quiet(value: bool) -> None:
    """Silence informational lines (row counts, success messages)."""
    global _QUIET
    _QUIET = bool(value)


def is_quiet() -> bool:
    return _QUIET
