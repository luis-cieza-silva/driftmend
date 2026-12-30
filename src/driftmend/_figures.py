"""Read the figures that a file has as text, such as "1.234,56".

A figure that Excel keeps as a number has no decimal mark. As text, "1.234" is 1234 in
some countries and 1.234 in others. One cell does not say it, and its column can.
"""

import re
from collections.abc import Iterable

COMMA, PERIOD = ",", "."
# It cannot be known: all that have a mark are as "1.234". The mark goes after it: "?.".
UNKNOWN = "?"

# Only digits, or with a decimal part that says nothing of the thousands.
_PLAIN = re.compile(r"(0|[1-9]\d*)?")
_THOUSANDS = {
    COMMA: re.compile(r"[1-9]\d{0,2}([. '’]\d{3})+"),
    PERIOD: re.compile(r"[1-9]\d{0,2}([, '’]\d{3})+"),
}
_ONE_GROUP = re.compile(r"[1-9]\d{0,2}[.,]\d{3}")
# A range or a list, such as "31-33" or "3111,7,8". A column with one has codes.
_CODES = re.compile(r"\d+(\s*[-,/–]\s*\d+)+")


def read_figure(value: object, mark: str = PERIOD) -> int | float | None:
    """Return the number that a text says, or None if it is not only a number.

    If the text can only be read with the other mark, it is read with that one. With a
    zero before, as in "007", it is a code.
    """
    text = _clean(value)
    if not text:
        return None
    for some in (mark, COMMA if mark == PERIOD else PERIOD):
        if (figure := _read(text, some)) is not None:
            return figure
    return None


def find_mark(values: Iterable[object]) -> str | None:
    """Return the decimal mark of some figures, or None if they do not have any mark.

    If some have one and some the other, each one is read with its own.
    """
    marks = set()
    unknown = set()
    for value in values:
        text = _clean(value).lstrip("+-")
        if _ONE_GROUP.fullmatch(text):
            unknown.add(COMMA if COMMA in text else PERIOD)
            continue
        read = [mark for mark in (COMMA, PERIOD) if _read(text, mark) is not None]
        if len(read) == 1:
            marks.add(read[0])
    if len(marks) == 1:
        return marks.pop()
    if marks:
        return PERIOD
    return UNKNOWN + "".join(sorted(unknown)) if unknown else None


def is_code(value: object) -> bool:
    return (
        isinstance(value, str)
        and read_figure(value) is None
        and bool(_CODES.fullmatch(value.strip()))
    )


def is_marked_figure(value: object) -> bool:
    """Tell whether it is a figure with a comma or a period. "3121" can be a code."""
    return bool(re.search(r"[.,]", _clean(value))) and read_figure(value) is not None


def has_one_group(value: object) -> bool:
    """Tell whether it is as "1.234", which can be read in two ways."""
    return bool(_ONE_GROUP.fullmatch(_clean(value).lstrip("+-")))


def _clean(value: object) -> str:
    return " ".join(value.split()) if isinstance(value, str) else ""


def _read(text: str, mark: str) -> int | float | None:
    sign = -1 if text[:1] == "-" else 1
    whole, found, decimals = text.lstrip("+-").partition(mark)
    if found and not (decimals.isascii() and decimals.isdigit()):
        return None
    if _THOUSANDS[mark].fullmatch(whole):
        whole = re.sub(r"\D", "", whole)
    elif not _PLAIN.fullmatch(whole) or not (whole or decimals):
        return None
    if found:
        return sign * float(f"{whole or 0}.{decimals}")
    return sign * int(whole)
