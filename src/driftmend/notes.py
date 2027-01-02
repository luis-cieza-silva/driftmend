"""What a command says to a person, before it is drawn in the terminal."""

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Row:
    """A short label with a place, a path or a line to copy, which is never cut."""

    label: str
    text: str


@dataclass(frozen=True, slots=True)
class Note:
    title: str
    example: str = ""
    where: str = ""
    why: str = ""
    to_do: str = ""
    # The first ones can give wrong data, and the minor ones are only worth a look.
    is_minor: bool = False
    # The sheets where it is.
    sheets: tuple[str, ...] = ()
    # What it is about, with a line for each one.
    which: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Part:
    """A block of the page with its title."""

    title: str = ""
    lines: tuple[str | Row, ...] = ()
    notes: tuple[Note, ...] = ()
    # One of rich.
    style: str = "bold"


@dataclass(frozen=True, slots=True)
class Page:
    """All that a command says: first the answer, and then the detail."""

    answer: str
    style: str
    # What to know with the answer, such as which table is there now.
    lines: tuple[str | Row, ...] = ()
    parts: tuple[Part, ...] = ()


def count(number: int, noun: str) -> str:
    return f"{number:,} {noun}{'' if number == 1 else 's'}"


def join_words(words: Sequence[str]) -> str:
    """Return "A", "A and B" or "A, B and C"."""
    return " and ".join(filter(None, [", ".join(words[:-1]), *words[-1:]]))
