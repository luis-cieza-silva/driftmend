"""Explain to a person what `check` and `run` found.

First the answer, and then always the same: what changed, how it affects the script and
how to fix it. It is the same for a new file and for a file that has new data. AI agents
get `check_view` and `run_view`.
"""

import json
import os
import re
import shlex
from collections.abc import Sequence
from dataclasses import dataclass

from driftmend.check import Check, Finding, Kind, ScriptError, Verdict
from driftmend.notes import Code, Page, Part, count, join_words
from driftmend.outcome import BrokenExample, Outcome, Run

# Without the names of a group of columns, which have another way to be changed.
_RENAMED = re.compile(
    r'"([^"›]+)" is now "([^"›]+)"(?: \(([\d,]+) of ([\d,]+) texts are the same\))?\.?'
)
# The marks that `form` puts in place of the characters that nobody sees.
_MARKED = re.compile(r"\[(?:(space)|(\d+) spaces|(line break))\]")
# How `check` ends the text of a change that a person has to confirm.
_DOUBT = " Check that it is the same data."
# Changes without an effect that are shown. All of them are in the JSON.
_MAX_HARMLESS = 8


@dataclass(frozen=True, slots=True)
class _Words:
    why: str
    to_do: str


_CHANGED = "What changed in the Excel file"
_AFFECTS = "How it affects your script"

_WORDS = {
    Kind.SHEET: _Words(
        "The script looks for a sheet that is not there any more.",
        "Use the sheet that has the data now.",
    ),
    Kind.NAME: _Words(
        "The script looks for the old name.",
        "If it is the same data, use the new name.",
    ),
    Kind.GONE: _Words(
        "The script needs that column.",
        "See if the data is in another column, or if the script can work without it.",
    ),
    Kind.PLACE: _Words(
        "The script would take another column in its place.",
        "Use the new place, or look for the column by its name.",
    ),
    Kind.CONTENT: _Words(
        "The script runs without an error, but it may be other data.",
        "Compare that column with the one of before.",
    ),
    Kind.PERIOD: _Words(
        "The script looks for a year or a month, and the file has others now.",
        "Decide which one the script should take.",
    ),
    Kind.UNIT: _Words(
        "The figures can be much bigger or smaller than before, without an error.",
        "Convert the figures in the script, or start another table.",
    ),
    Kind.LETTERS: _Words(
        "The script does not find a text if its letters are damaged.",
        "Compare that text with the one of before.",
    ),
    Kind.TEXT: _Words(
        "The script does not read them as numbers.",
        "Turn them into numbers in the script.",
    ),
    Kind.ROWS: _Words(
        "If they are data, they are missing in the table.",
        "Look at those rows in the Excel file.",
    ),
    Kind.TABLE_NAME: _Words(
        "What uses the table may look for the old name.",
        "If it is the same data, the script can keep the old name in the table.",
    ),
    Kind.TABLE: _Words(
        "The table is not like the last one.",
        "Compare the new table with the last one.",
    ),
    Kind.LIMIT: _Words(
        "driftmend could not check that part.",
        "Review that part of the table yourself.",
    ),
}


def explain_check(check: Check, script: str, file: str) -> Page:
    """Return the page of `check`."""
    parts = _explain_findings(check, script)
    if check.is_clear:
        lines = ("driftmend can repair the script: use drm run with --fix.",)
        parts.append(Part("How to fix it", lines))
    parts += _explain_harmless(check)
    if not check.problem:
        ran = f"The script ran {check.runs:,} times on copies. Nothing was changed."
        parts.append(Part(lines=(ran,), style="dim"))
    lines = (check.problem,) if check.problem else ()
    if check.verdict is Verdict.NOT_AFFECTED:
        return Page(
            f"{file} does not affect {script}", "bold green", lines, tuple(parts)
        )
    if check.verdict is Verdict.AFFECTED:
        what = "fails with" if check.error else "gives a wrong table with"
        return Page(f"{script} {what} {file}", "bold red", lines, tuple(parts))
    answer = f"{script} may give a wrong table with {file}: a person has to look at it"
    if check.problem:
        answer = f"{script} could not be checked with {file}"
    return Page(answer, "bold yellow", lines, tuple(parts))


def explain_run(
    run: Run, function: str = "", place: str = "", in_python: bool = False
) -> Page:
    """Return the page of `run`, `accept`, `confirm` and `undo`.

    If the code is a function that is not in its own script, `function` is its name and
    `place` is where its lines are. With `in_python`, what to do is said for Python.
    """
    who = function or "the script"
    script = place or os.path.basename(run.folder) or "the script"
    answer, style = _answer(run, who)
    parts = [*_explain_earlier(run)]
    if run.broken:
        text = f"{_capitalize(who)} has to work with the new file and the earlier ones."
        lines = (*map(_tell_broken, run.broken), text)
        parts.append(
            Part(f"Earlier files that {who} does not work with any more", lines)
        )
    if run.check and run.outcome in (Outcome.REPAIRED, Outcome.ACCEPTED):
        # It is already solved, so only what was different matters.
        lines = tuple(_tell_change(finding)[0] for finding in run.check.findings)
        if lines:
            parts.append(Part(_CHANGED, lines))
    elif run.check:
        # What does not affect the script is only in `check` and for AI agents.
        parts += _explain_findings(run.check, script, function)
    if run.left_out_index and run.outcome in (Outcome.FIRST, Outcome.ACCEPTED):
        some = ", ".join(map(str, run.left_out_index))
        text = f"The names of the rows ({some}...) are not saved in the table."
        lines = (text, "If they are data, such as years, end with .reset_index().")
        parts.append(Part("Check this", lines))
    # With a function, the line to add already asks if it is the same data.
    if run.guesses and not (function and _has_line_for_all(run)):
        parts.append(_explain_guesses(run))
    if run.outcome is Outcome.STOPPED:
        parts += _tell_how_to_continue(run, script, function, in_python)
    elif lines := _tell_what_is_next(run):
        parts.append(Part(lines=lines))
    return Page(answer, style, _tell_state(run), tuple(parts))


def explain_history(records: Sequence[dict]) -> Page:
    if not records:
        return Page("There are no runs of this script", "bold")
    lines = []
    for record in records:
        when = record.get("when", "")[:16].replace("T", " ")
        parts = [record["outcome"], record.get("file", "")]
        lines.append(f"{record['number']}  {when}  {'  '.join(parts)}")
    title = f"{count(len(records), 'run')} of this script, from the first to the last"
    return Page(title, "bold", tuple(lines))


def _answer(run: Run, who: str) -> tuple[str, str]:
    out = _shorten(run.out)
    rows = count(run.rows or 0, "row")
    match run.outcome:
        case Outcome.STOPPED:
            return _tell_stop(run, who)
        case Outcome.FIRST:
            return f"{out} is ready: {rows} of {run.file}", "bold green"
        case Outcome.WITH_DOUBTS:
            text = f"{out} is ready, with doubts: {rows} of {run.file}"
            return text, "bold yellow"
        case Outcome.REPAIRED:
            text = f"Script repaired, and {out} is ready: {rows} of {run.file}"
            return text, "bold green"
        case Outcome.ACCEPTED:
            text = f"Accepted, and {out} is ready: {rows} of {run.file}"
            return text, "bold green"
        case Outcome.UNDONE:
            return f"{run.changed[0]} is as it was before the repair", "bold green"
    return f"{out} is ready: {rows} of {run.file}", "bold green"


def _tell_stop(run: Run, who: str) -> tuple[str, str]:
    is_there = run.last_delivery or os.path.exists(run.out)
    start = f"{_shorten(run.out)} was not {'updated' if is_there else 'created'}"
    if run.broken:
        text = f"{who} does not work with an earlier file any more"
        return f"{start}: {text}", "bold red"
    if run.check and run.check.problem:
        return f"{start}: {who} could not be checked with {run.file}", "bold yellow"
    if run.check and run.check.verdict is Verdict.AFFECTED:
        if run.check.error:
            return f"{start}: {who} fails with {run.file}", "bold red"
        sure = {finding.kind for finding in run.check.findings if finding.is_sure}
        if run.has_table and sure <= {Kind.TABLE, Kind.GONE}:
            # The table is another one, and only a person knows if it is right.
            return f"{start}: review the new table first", "bold yellow"
        return f"{start}: {who} gives a wrong table with {run.file}", "bold red"
    return f"{start}: the table of {run.file} may be wrong", "bold yellow"


def _tell_state(run: Run) -> tuple[str, ...]:
    """Say which table is there now, and with what the file was compared."""
    lines = []
    if run.outcome is Outcome.UNDONE:
        lines.append(f"It does not work with {run.file} any more.")
        lines.append("The tables that were delivered stay as they are.")
    if run.outcome is Outcome.STOPPED:
        if last := run.last_delivery:
            # The same file can have new data each time.
            name = f"{last.file}, of " if last.file != run.file else ""
            text = f"It still has the data of {name}{last.when[:10]}."
            if last.stops > 1:
                text += f" It stopped {last.stops} times since then."
            lines.append(text)
    elif run.compared_with not in ("", run.file):
        lines.append(f"{run.file} was compared with {run.compared_with}.")
    if run.check and run.check.problem:
        lines.append(run.check.problem)
    return tuple(lines)


def _explain_findings(check: Check, script: str, function: str = "") -> list[Part]:
    """Say what changed, how it affects the script and how to fix it."""
    error = _tell_python_error(check, script)
    if not check.findings:
        if not error:
            return []
        text = "Nothing in its columns or its sheets explains the error."
        return [Part(_CHANGED, (text,)), Part(_AFFECTS, error)]
    # First what is sure. What is different in the table is an effect of the others.
    findings = sorted(check.findings, key=lambda found: not found.is_sure)
    causes = [found for found in findings if found.kind is not Kind.TABLE]
    effects = [found for found in findings if found.kind is Kind.TABLE]
    if not causes:
        causes, effects = effects, []
    in_table = [line for found in effects for line in _tell_change(found)]
    parts = [
        Part(_CHANGED, _number([_tell_change(found) for found in causes])),
        Part(
            _AFFECTS,
            (
                *_number([(_tell_effect(f, script, function),) for f in causes]),
                *in_table,
                *error,
            ),
        ),
    ]
    if function or not check.is_clear:
        fixes = _number([_tell_fix(found, function) for found in causes])
        if function and not all(map(_write_rename, causes)):
            # The line that is given already works with them.
            text = f"After that, {function} must still work with the earlier files."
            fixes = (*fixes, text)
        if fixes:
            parts.append(Part("How to fix it", fixes))
    return parts


def _number(items: Sequence[tuple[str | Code, ...]]) -> tuple[str | Code, ...]:
    """Join the lines of each item, with its number if there are several."""
    if len(items) == 1:
        return items[0]
    lines: list[str | Code] = []
    for number, item in enumerate(items, start=1):
        if item:
            lines += [f"{number}. {item[0]}", *item[1:]]
    return tuple(lines)


def _explain_harmless(check: Check) -> list[Part]:
    if not check.harmless:
        return []
    lines = check.harmless[:_MAX_HARMLESS]
    if (more := len(check.harmless) - _MAX_HARMLESS) > 0:
        lines.append(f"And {more:,} more. Use --json to see them.")
    return [Part("It also changed, and does not affect it", tuple(lines))]


def _tell_change(finding: Finding) -> tuple[str, ...]:
    # The advice has its own part.
    text = finding.text.removesuffix(_DOUBT)
    is_doubt = text != finding.text
    if finding.kind is Kind.NAME and (found := _RENAMED.fullmatch(text)):
        how = "may now be called" if is_doubt else "is now called"
        lines = [f'The column "{found[1]}" {how} "{found[2]}".']
        if found[3]:
            some = "Its" if found[3] == found[4] else f"{found[3]} of its"
            lines.append(f"{some} {found[4]} texts are the same as before.")
        return tuple(lines)
    if finding.kind is Kind.GONE and text.startswith('"'):
        text = f"The column {text}"
    return (text if text.endswith((".", "?", ")")) else f"{text}.",)


def _tell_effect(finding: Finding, script: str, function: str) -> str:
    """Say why it matters, and in which lines."""
    text = _WORDS[finding.kind].why
    if function:
        text = text.replace("The script", function)
    if finding.lines:
        lines = join_words([str(line) for line in finding.lines])
        noun = "line" if len(finding.lines) == 1 else "lines"
        text = f"{text.removesuffix('.')} ({script}, {noun} {lines})."
    if not finding.is_sure and finding.kind is not Kind.LIMIT:
        text = f"It may not matter. {text}"
    return text


def _tell_python_error(check: Check, script: str) -> tuple[str, ...]:
    if not (error := check.error):
        return ()
    where = f" ({script}, line {error.line})" if error.line else ""
    return (f"Python error{where}: {_tell_error(error)}",)


def _tell_fix(finding: Finding, function: str) -> tuple[str | Code, ...]:
    if finding.kind is Kind.NAME and not function and finding.text.endswith(_DOUBT):
        return ()  # The page asks if it is the same data, with the command to use.
    if function and (code := _write_rename(finding)):
        # With the new name only, it would not work with the earlier files.
        text = "If it is the same data, add this line after you read the file:"
        return (text, "", Code(code))
    text = _WORDS[finding.kind].to_do
    if function:
        # This is only our text, and never the one of the file.
        text = text.replace("the script", function)
    return (text,)


def _write_rename(finding: Finding) -> str:
    """Return the line that gives a column its old name, or nothing if it is not sure.

    A name with characters that cannot be known from its marks has no line.
    """
    found = _RENAMED.match(finding.text)
    if finding.kind is not Kind.NAME or not found or "look the same" in finding.text:
        return ""
    names = [
        _MARKED.sub(
            lambda mark: "\n" if mark[3] else " " * int(mark[2] or 1), found[number]
        )
        for number in (2, 1)
    ]
    if any("[special space]" in name for name in names):
        return ""
    new, old = (json.dumps(name, ensure_ascii=False) for name in names)
    return f"df = df.rename(columns={{{new}: {old}}})"


def _has_line_for_all(run: Run) -> bool:
    findings = run.check.findings if run.check else []
    lines = sum(bool(_write_rename(finding)) for finding in findings)
    return lines >= len(run.guesses) and not any(
        guess.same_name_letter for guess in run.guesses
    )


def _explain_earlier(run: Run) -> list[Part]:
    parts = []
    if run.earlier:
        lines = (
            f"Review their tables in {_shorten(run.folder)}/forms",
            f"Start with {run.first_earlier}: the others are compared with it.",
        )
        title = f"The script made the table of {count(run.earlier, 'earlier file')}"
        parts.append(Part(title, lines))
    if run.left_out:
        lines = tuple(f"{name}: {why}" for name, why in run.left_out)
        parts.append(Part("Earlier files that were not kept", lines))
    return parts


def _explain_guesses(run: Run) -> Part:
    is_done = run.outcome is Outcome.REPAIRED
    lines = []
    for guess in run.guesses:
        lines.append(
            f'"{guess.before}" (column {guess.before_letter}) '
            f"{'is now' if is_done else 'may now be'} "
            f'"{guess.after}" (column {guess.after_letter})'
        )
        if guess.same_name_letter and not is_done:
            column = guess.same_name_letter
            lines.append(f"Careful: the old name is now in column {column}.")
    title = "You confirmed that it is the same data" if is_done else ""
    return Part(title or "Is it the same data?", tuple(lines), style="bold yellow")


def _tell_what_is_next(run: Run) -> tuple[str | Code, ...]:
    """Say what to know after a table was delivered."""
    if run.outcome is Outcome.FIRST:
        return ("Review this table: the next files are compared with this one.",)
    if run.outcome is Outcome.WITH_DOUBTS:
        return ("The next files are not compared with this one.",)
    if run.outcome is Outcome.REPAIRED:
        changed, forms = run.changed
        return (
            f"{changed} now works with this file and also with the earlier ones.",
            f"Keep {forms} next to it: it has the names of each file.",
            "To go back to the script before the repair, in the terminal:",
            Code(f"drm undo {shlex.quote(changed)}"),
        )
    return ()


def _tell_how_to_continue(
    run: Run, script: str, function: str, in_python: bool
) -> list[Part]:
    in_python = in_python or bool(function)
    name = shlex.quote(script)
    parts = []
    lines: list[str | Code] = []
    if function:
        if run.guesses or run.can_be_repaired:
            text = (
                "It can make the change for you if the function is called transform "
                "and is in its own .py file."
            )
            parts.append(Part("Or let driftmend fix it", (text,)))
    else:
        if run.repair_problem:
            lines.append(f"It was not repaired. {run.repair_problem}")
        elif run.can_be_repaired:
            how = "fix=True to driftmend.run" if in_python else "--fix to the command"
            lines.append(f"To repair the script, add {how}.")
        if run.guesses:
            where = ", in the terminal" if in_python else ""
            lines.append(f"If it is the same data, repair the script{where}:")
            lines.append(Code(f"drm confirm {name}"))
        lines.append("To repair it by hand, correct the script and run it again.")
        parts.append(Part("What to do now", tuple(lines)))
    if run.has_table and not any(example.error for example in run.broken):
        accept = "result = result.accept()" if in_python else f"drm accept {name}"
        table = f"{_shorten(run.folder)}/pending/table.csv"
        steps = (
            "1. Open the new table:",
            Code(table),
            "2. If it is right, approve it:",
            Code(accept),
        )
        parts.append(Part("If you think that the new table is right", steps))
    return parts


def _tell_broken(example: BrokenExample) -> str:
    if error := example.error:
        where = f"line {error.line}: " if error.line else ""
        return f"{example.file}: {where}{_tell_error(error)}"
    return f"{example.file}: {example.difference}"


def _tell_error(error: ScriptError) -> str:
    return f"{error.type}: {error.message}"


def _shorten(path: str) -> str:
    """Leave out the current folder."""
    return path.removeprefix(os.path.join(os.getcwd(), ""))


def _capitalize(text: str) -> str:
    """Start a sentence, without changing the name of a function."""
    return "The script" if text == "the script" else text
