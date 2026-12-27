"""The `xltidy` command."""

import json
from pathlib import Path
from typing import Annotated

import typer

from xltidy.book import ReadError
from xltidy.check import TIMEOUT, Verdict, check_script
from xltidy.check_view import as_data as check_as_data
from xltidy.check_view import render as render_check
from xltidy.check_view import tell as tell_check
from xltidy.compare import EXTENSIONS, compare_files, find_files
from xltidy.compare_view import as_data, tell
from xltidy.compare_view import render as render_comparison
from xltidy.human import Screen
from xltidy.inspection import (
    DEFAULT_CELL_LIMIT,
    RequestError,
    list_sheets,
    render,
    show_cells,
    show_differences,
    summarize,
)
from xltidy.read import read_book

app = typer.Typer(no_args_is_help=True)

# An empty metavar hides "<bool>", which looks as if the option needed a value.
_FLAG = ""
_File = Annotated[
    Path,
    typer.Argument(exists=True, dir_okay=False, help="The Excel file: .xlsx or .xls."),
]
_ForAI = Annotated[
    bool,
    typer.Option(
        "--ai",
        metavar=_FLAG,
        help="Print compact text with exact values, for an AI agent. Without it, the "
        "output is for people.",
    ),
]


@app.callback(
    epilog="""How to use it:

  1. See what a file has:              xltidy inspect report.xlsx
  2. See what changed between files:   xltidy compare 2023.xlsx 2024.xlsx
  3. See if it affects your script:

     xltidy check transform.py --before 2023.xlsx --after 2024.xlsx

To see the options of a command: xltidy compare --help"""
)
def main() -> None:
    """Find what changed in the Excel files that your scripts read."""


@app.command(
    epilog="""Examples:

  xltidy inspect report.xlsx
  xltidy inspect report.xlsx --list-sheets
  xltidy inspect report.xlsx --sheet "Table 1" --range A1:F40"""
)
def inspect(
    file: _File,
    sheet: Annotated[
        str | None,
        typer.Option(
            help="Show the cells of one sheet, by name or by position: 1 or sheet1 "
            "is the first, and -1 or sheet-1 is the last."
        ),
    ] = None,
    cell_range: Annotated[
        str | None,
        typer.Option("--range", help="Show only these cells, such as A1:F40."),
    ] = None,
    limit: Annotated[
        int | None,
        typer.Option(
            min=1,
            help="Most cells to show in a sheet or range. "
            f"By default it is {DEFAULT_CELL_LIMIT:,}, or fewer if they are long.",
        ),
    ] = None,
    all_numbers: Annotated[
        bool,
        typer.Option(
            "--all-numbers",
            metavar=_FLAG,
            help="With --ai, show every number of a sheet or range. Without it, a long "
            "run of numbers in a row shows only the first and the last one.",
        ),
    ] = False,
    only_sheets: Annotated[
        bool,
        typer.Option(
            "--list-sheets",
            metavar=_FLAG,
            help="Show only how many sheets it has and which.",
        ),
    ] = False,
    differences: Annotated[
        bool,
        typer.Option(
            "--differences",
            metavar=_FLAG,
            help="Show only what changes in the sheets that have the layout of "
            "another one. Add --sheet to see only one.",
        ),
    ] = False,
    for_ai: _ForAI = False,
    as_json: Annotated[
        bool, typer.Option("--json", metavar=_FLAG, help="Print JSON, for programs.")
    ] = False,
) -> None:
    """Show what an Excel file contains.

    Without options, show the list of sheets and the first rows of one.
    """
    has_cell_options = all_numbers or any(
        option is not None for option in (sheet, cell_range, limit)
    )
    try:
        if only_sheets and has_cell_options:
            raise RequestError(
                "--list-sheets cannot be used with --sheet, --range, --limit or "
                "--all-numbers."
            )
        if differences and (
            only_sheets or cell_range is not None or limit or all_numbers
        ):
            raise RequestError(
                "--differences cannot be used with --list-sheets, --range, --limit or "
                "--all-numbers."
            )
        if for_ai and as_json:
            raise RequestError("Use --ai or --json, not both.")
        book = read_book(file)
        if only_sheets:
            result = list_sheets(book)
        elif differences:
            result = show_differences(book, sheet)
        elif not has_cell_options:
            result = summarize(book)
        else:
            # People see a table, and programs need every value.
            short = for_ai and not all_numbers
            result = show_cells(book, sheet, cell_range, limit, short_numbers=short)
    except (ReadError, RequestError) as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(code=1) from error
    if as_json:
        typer.echo(json.dumps(result, ensure_ascii=False))
    elif for_ai:
        typer.echo(render(result))
    elif only_sheets:
        Screen().show_sheets(result)
    elif differences:
        Screen().show_text(render(result))
    elif has_cell_options:
        Screen().show_sheet(result)
    else:
        Screen().show_summary(result, list_sheets(book), str(file))


@app.command(
    epilog="""Examples:

  xltidy compare reports/
  xltidy compare 2023.xlsx 2024.xlsx
  xltidy compare reports/ --ai

The exit code is 0 if all have the same form, 1 if something changed, and 2 if a file
could not be compared."""
)
def compare(
    paths: Annotated[
        list[Path],
        typer.Argument(
            exists=True,
            metavar="<folder or files>",
            help="A folder with Excel files, or two or more files.",
        ),
    ],
    for_ai: _ForAI = False,
    as_json: Annotated[
        bool, typer.Option("--json", metavar=_FLAG, help="Print JSON, for programs.")
    ] = False,
) -> None:
    """Say which Excel files changed their form, and what changed.

    The form is where each column is and its name, the unit and the sheets. New
    figures, dates, notes and rows are not a change.
    """
    files = find_files(paths)
    error = None
    if for_ai and as_json:
        error = "Use --ai or --json, not both."
    elif len(files) < 2:
        found = "is only one Excel file" if files else "are no Excel files"
        kinds = ", ".join(sorted(EXTENSIONS))
        error = f"There {found} to compare ({kinds}). It needs two or more."
    if error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(code=2)
    comparison = compare_files(files)
    if as_json:
        typer.echo(json.dumps(as_data(comparison), ensure_ascii=False))
    elif for_ai:
        typer.echo(render_comparison(comparison))
    else:
        Screen().show_lines(tell(comparison))
    if comparison.problems:
        raise typer.Exit(code=2)
    if comparison.has_changes:
        raise typer.Exit(code=1)


@app.command(
    epilog="""Examples:

  xltidy check transform.py --before 2023.xlsx --after 2024.xlsx

The script needs a function transform(path) that reads one Excel file with pandas and
returns a DataFrame. It has to do nothing else, because it runs many times. It runs in
this computer with your permissions, on copies of the files.

The exit code is 0 if the change does not affect the script, 1 if it does, and 2 if it
is not sure."""
)
def check(
    script: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, help="The Python script: .py."),
    ],
    before: Annotated[
        Path,
        typer.Option(exists=True, dir_okay=False, help="A file that it reads well."),
    ],
    after: Annotated[
        Path, typer.Option(exists=True, dir_okay=False, help="The new file.")
    ],
    timeout: Annotated[
        int, typer.Option(min=1, help="Most seconds to wait for the script.")
    ] = TIMEOUT,
    for_ai: _ForAI = False,
    as_json: Annotated[
        bool, typer.Option("--json", metavar=_FLAG, help="Print JSON, for programs.")
    ] = False,
) -> None:
    """Say if what changed in a file affects your script, and in which lines.

    It changes neither the files nor the script, and saves nothing.
    """
    if for_ai and as_json:
        typer.echo("Error: Use --ai or --json, not both.", err=True)
        raise typer.Exit(code=2)
    result = check_script(script, before, after, timeout=timeout)
    if as_json:
        typer.echo(json.dumps(check_as_data(result), ensure_ascii=False))
    elif for_ai:
        typer.echo(render_check(result))
    else:
        Screen().show_lines(tell_check(result))
    if result.verdict is not Verdict.NOT_AFFECTED:
        raise typer.Exit(code=1 if result.verdict is Verdict.AFFECTED else 2)
