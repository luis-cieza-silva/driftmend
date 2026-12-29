"""What people see. The complete output, for AI agents, is tested with each command."""

import io
from datetime import date, datetime

import pytest
import xlsxwriter
from rich.console import Console
from typer.testing import CliRunner

from driftmend._shared import HIDDEN_WARNING
from driftmend.book import Book, BookWarning, Cell, CellType, Visibility
from driftmend.cli import app
from driftmend.detect import FileType
from driftmend.human import Screen
from driftmend.inspection import (
    list_sheets,
    render,
    show_cells,
    show_differences,
    summarize,
)

from .sheets import make_sheet


def draw(show, width=100, encoding="utf-8", **options):
    """Return what `show` prints on a terminal of this width."""
    file = io.TextIOWrapper(io.BytesIO(), encoding=encoding, newline="")
    show(Screen(Console(file=file, width=width, highlight=False, **options)))
    file.flush()
    return file.buffer.getvalue().decode(encoding)


def make_book(*sheets):
    return Book("report.xlsx", FileType.XLSX, list(sheets))


def draw_cells(rows, width=100, cells=None, **options):
    book = make_book(make_sheet(rows, **options))
    data = show_cells(book, None, cells)
    text = draw(lambda screen: screen.show_sheet(data), width)
    return text.partition("\nCells ")[2].splitlines()[1:]


ROWS = [
    ["Exports by sector, 2024"],
    ["Sector", "Jan", "Feb"],
    ["Copper", 1258549981.34, 0.8345160538837944],
    ["Year", 2024, 5],
]


def test_cells_are_placed_as_in_excel():
    lines = draw_cells(ROWS)

    assert lines[:5] == [
        "     A       B                 C",
        "  1  Exports by sector, 2024",
        "  2  Sector  Jan               Feb",
        "  3  Copper  1,258,549,981.34  0.8345",
        "  4  Year                2024       5",
    ]
    assert "Some numbers are rounded here to be easy to read, not in the file." in lines


def test_a_long_text_never_covers_another_cell():
    lines = draw_cells([["x" * 60, "next"], ["y" * 60, None]])

    assert lines[1] == f"  1  {'x' * 23}…  next"
    assert lines[2] == f"  2  {'y' * 60}"


def test_a_gap_between_rows_is_visible():
    lines = draw_cells([["a"], [None], [None], ["b"]])

    assert lines[1:4] == ["  1  a", "", "  4  b"]


def test_columns_that_do_not_fit_are_counted():
    lines = draw_cells([[f"column {n}" for n in range(20)]], width=60)

    assert all(len(line) <= 60 for line in lines)
    assert "… 15 more columns on the right." in "\n".join(lines)


def test_dates_are_written_without_an_empty_time():
    values = [date(2026, 8, 31), datetime(2026, 8, 31), datetime(2026, 8, 31, 9, 30)]
    sheet = make_sheet([[None], [None], [None], ["T00:00:00"]])
    for row, value in enumerate(values, start=1):
        sheet.cells[row, 1] = Cell(row, 1, value, CellType.DATE)

    text = draw(lambda s: s.show_sheet(show_cells(make_book(sheet), None, None)))

    lines = text.partition("\nCells ")[2].splitlines()[2:]
    assert [line.split(maxsplit=1)[1] for line in lines[:4]] == [
        *("2026-08-31", "2026-08-31", "2026-08-31 09:30:00", "T00:00:00")
    ]


def test_hidden_cells_are_mentioned():
    text = "\n".join(draw_cells([["a"], ["b"]], hidden_rows={2}))

    assert "Excel hides, shown in gray: 1." in text


@pytest.mark.parametrize(
    ("value", "shown"),
    [
        (0, "0"),
        (2024, "2024"),
        (1234567, "1,234,567"),
        (-0.5, "-0.5"),
        (1234.5, "1,234.50"),
        (0.00001234, "1.23e-05"),
        (True, "TRUE"),
    ],
)
def test_numbers(value, shown):
    sheet = make_sheet([[value]])
    if value is True:
        sheet.cells[1, 1] = type(sheet.cells[1, 1])(1, 1, True, CellType.BOOLEAN)
    data = show_cells(make_book(sheet), None, None)

    assert f"  1  {shown:>3}\n" in draw(lambda screen: screen.show_sheet(data))


def test_hidden_content_has_its_own_section():
    rows = [["Region", 2023, 2024], ["Lima", 1, 2], ["Cusco", 3, 4]]
    secret = make_sheet([["draft"]], "Secret", visibility=Visibility.HIDDEN)
    book = make_book(make_sheet(rows, hidden_columns={2}), secret)

    summary, sheets = summarize(book), list_sheets(book)
    text = draw(lambda screen: screen.show_summary(summary, sheets, "report.xlsx"))

    assert "Hidden in Excel\n" in text
    assert (
        "! Data: column B, 3 cells. Similar to the visible table next to it.\n" in text
    )
    assert "! Secret: the whole sheet, 1 cell.\n" in text


def test_hidden_content_is_mentioned_with_too_many_sheets():
    book = make_book(
        *(make_sheet([["a"], ["b"]], f"S{n}", hidden_rows={2}) for n in range(900))
    )
    book.warnings = [BookWarning(HIDDEN_WARNING, "S1", ("A2",))]
    summary, sheets = summarize(book), list_sheets(book)
    assert "omitted" in summary

    text = draw(lambda screen: screen.show_summary(summary, sheets, "report.xlsx"))

    assert "Hidden in Excel" not in text
    assert HIDDEN_WARNING in text


def test_the_summary_shows_each_sheet_in_one_line():
    sheets = [make_sheet(ROWS, f"20{n}") for n in range(10, 60)]
    book = make_book(*sheets)

    text = draw(
        lambda s: s.show_summary(summarize(book), list_sheets(book), "my report.xlsx")
    )

    assert "2010      10  A1:C4" in " ".join(text.split("  1  ")[1].split("\n")[:1])
    assert "… 10 more. Use --list-sheets to see all." in text
    assert "First rows of 2010" in text
    assert "driftmend inspect 'my report.xlsx' --sheet 2010" in text
    assert len(text.splitlines()) < 70


def test_texts_cannot_add_styles_or_control_the_terminal():
    bad = "[red]a[/red]\x1b[2J\n\u202eb"
    book = make_book(
        make_sheet([[bad], [f"{bad}2"], *[["same"]] * 9], bad),
        make_sheet([[bad], [f"{bad}3"], *[["same"]] * 9], f"{bad}4"),
    )

    def show(screen):
        screen.show_summary(summarize(book), list_sheets(book), bad)
        screen.show_sheet(show_cells(book, "1", None))
        screen.show_text(render(show_differences(book)))

    text = draw(show, width=200)

    assert "\x1b" not in text
    assert "\u202e" not in text
    assert "[red]a[/red]\\x1b[2J \\u202eb" in text


def test_a_terminal_with_few_characters():
    data = show_cells(make_book(make_sheet([["ñandú", 1], ["x" * 90, 2]])), None, None)

    text = draw(lambda screen: screen.show_sheet(data), width=50, encoding="ascii")

    assert "?and?" in text
    assert "xxx. " in text


# The commands.


@pytest.fixture
def file(tmp_path):
    path = tmp_path / "report.xlsx"
    with xlsxwriter.Workbook(path) as workbook:
        workbook.add_worksheet().write("A1", "Region")
    return str(path)


def test_the_commands_are_for_people_by_default(file):
    def run(*arguments):
        result = CliRunner().invoke(app, arguments)
        assert result.exit_code == 0, result.output
        return result.stdout

    assert "First rows of Sheet1" in run("inspect", file)
    assert "Cells A1:A1" in run("inspect", file, "--sheet", "1")
    assert "Sheet1" in run("inspect", file, "--list-sheets")


def test_ai_and_json_do_not_go_together(file):
    result = CliRunner().invoke(app, ["inspect", file, "--ai", "--json"])

    assert result.exit_code == 1
    assert "not both" in result.stderr
