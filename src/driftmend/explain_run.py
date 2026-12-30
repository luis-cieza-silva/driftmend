"""Explain to a person what `check` and `run` found.

First the answer, then each thing that matters for the script, with the line where it is
used, why it matters and what to do. AI agents get `check_view` and `run_view`.
"""

import os
import re
from collections.abc import Sequence
from dataclasses import dataclass

from driftmend.check import Check, Finding, Kind, ScriptError, Verdict
from driftmend.notes import Note, Page, Part, count, join_words
from driftmend.outcome import BrokenExample, Outcome, Run

# Without the names of a group of columns, which have another way to be changed.
_RENAMED = re.compile(r'"([^"›]+)" is now "([^"›]+)"')
# Changes without an effect that are shown. All of them are in the JSON.
_MAX_HARMLESS = 8


@dataclass(frozen=True, slots=True)
class _Words:
    why: str
    to_do: str


_WORDS = {
    Kind.SHEET: _Words(
        "The script looks for the sheet of before.",
        "See which sheet has the data now, and use its name in the script.",
    ),
    Kind.NAME: _Words(
        "The script looks for the name of before.",
        "If it is the same data, use the new name in the script.",
    ),
    Kind.GONE: _Words(
        "The script needs that column.",
        "See if the data is in another column, or if the script can go on without it.",
    ),
    Kind.PLACE: _Words(
        "The script would take another column in its place.",
        "Use the new place in the script, or look for the column by its name.",
    ),
    Kind.CONTENT: _Words(
        "It may be other data, although the script reads it without an error.",
        "Compare that column in the two files.",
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
        "A text with damaged letters is not the same text for the script.",
        "Compare that text in the two files.",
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
        "What uses the table may look for the name of before.",
        "If it is the same data, the script can keep the name of before.",
    ),
    Kind.TABLE: _Words(
        "The table would not have the same data as before.",
        "Compare the new table with the one before.",
    ),
    Kind.LIMIT: _Words(
        "driftmend could not check that part.",
        "Review that part of the table yourself.",
    ),
}


def explain_check(check: Check, script: str, file: str) -> Page:
    """Return the page of `check`."""
    parts = [*_explain_findings(check, script)]
    if check.is_clear:
        lines = ("driftmend can repair the script: use drm run with --fix.",)
        parts.append(Part("What to do now", lines))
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


def explain_run(run: Run, function: str = "", place: str = "") -> Page:
    """Return the page of `run`, `accept`, `confirm` and `undo`.

    If the code is a function that is not in its own script, `function` is its name and
    `place` is where its lines are.
    """
    answer, style = _answer(run, function or "the script")
    script = place or os.path.basename(run.folder) or "the script"
    parts = [*_explain_earlier(run)]
    if run.broken:
        who = function or "The script"
        text = f"{who} has to read the new file and also those of before."
        lines = (*map(_tell_broken, run.broken), text)
        title = f"Files of before that {function or 'the script'} does not read well"
        parts.append(Part(title, lines))
    if run.check and run.outcome in (Outcome.REPAIRED, Outcome.ACCEPTED):
        # It is already solved, so only what was different matters.
        lines = tuple(_name_finding(finding) for finding in run.check.findings)
        if lines:
            parts.append(Part(f"What changed in {run.file}", lines))
    elif run.check:
        parts += _explain_findings(run.check, script, function)
    if run.left_out_index and run.outcome in (Outcome.FIRST, Outcome.ACCEPTED):
        some = ", ".join(map(str, run.left_out_index))
        text = f"The names of the rows ({some}...) are not saved in the table."
        lines = (text, "If they are data, such as years, end with .reset_index().")
        parts.append(Part("Check this", lines))
    if run.guesses:
        parts.append(_explain_guesses(run))
    if function:
        lines = _tell_what_to_do_in_python(run, function)
    else:
        lines = _tell_what_to_do(run, script)
    if lines:
        title = "What to do now" if run.outcome is Outcome.STOPPED else ""
        parts.append(Part(title, lines))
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
    start = f"Stopped with {run.file}"
    if run.broken:
        return f"{start}: {who} does not read well a file of before", "bold red"
    if run.check and run.check.problem:
        return f"{start}: {who} could not be checked", "bold yellow"
    if run.check and run.check.verdict is Verdict.AFFECTED:
        what = "fails" if run.check.error else "gives a wrong table"
        return f"{start}: {who} {what} with it", "bold red"
    return f"{start}: the table may be wrong", "bold yellow"


def _tell_state(run: Run) -> tuple[str, ...]:
    """Say which table is there now, and with what the file was compared."""
    lines = []
    out = _shorten(run.out)
    if run.outcome is Outcome.UNDONE:
        lines.append(f"It does not read {run.file} any more.")
        lines.append("The tables that were delivered stay as they are.")
    if run.outcome is Outcome.STOPPED:
        lines.append(f"{out} was not changed.")
        if last := run.last_delivery:
            lines[0] = f"{out} still has the data of {last.file}, of {last.when[:10]}."
            if last.stops > 1:
                lines.append(f"It stopped {last.stops} times since then.")
    if run.compared_with:
        lines.append(f"Compared with {run.compared_with}.")
    if run.check and run.check.problem:
        lines.append(run.check.problem)
    return tuple(lines)


def _explain_findings(check: Check, script: str, function: str = "") -> list[Part]:
    parts = []
    if error := check.error:
        where = f" in line {error.line}" if error.line else ""
        if function and where:
            where += f" of {script}"
        title = f"The error of {function or 'the script'}{where}"
        parts.append(Part(title, (_tell_error(error),)))
    # First what is sure, and the cause before what it does to the table.
    findings = sorted(
        check.findings, key=lambda found: (not found.is_sure, found.kind is Kind.TABLE)
    )
    if findings:
        title = f"{count(len(findings), 'thing')} to review"
        notes = tuple(_explain(f, script, check.is_clear, function) for f in findings)
        parts.append(Part(title, notes=notes, style="bold yellow"))
    elif check.error:
        text = "The reason is not in the columns or the sheets that changed."
        parts.append(Part(lines=(text,)))
    if check.harmless:
        lines = check.harmless[:_MAX_HARMLESS]
        if (more := len(check.harmless) - _MAX_HARMLESS) > 0:
            lines.append(f"And {more:,} more. Use --json to see them.")
        parts.append(
            Part("What changed and does not matter for the script", tuple(lines))
        )
    return parts


def _explain(
    finding: Finding, script: str, all_clear: bool, function: str = ""
) -> Note:
    words = _WORDS[finding.kind]
    where = ""
    if finding.lines:
        lines = join_words([str(line) for line in finding.lines])
        where = f"{'line' if len(finding.lines) == 1 else 'lines'} {lines} of {script}"
    why = words.why
    if not finding.is_sure and finding.kind is not Kind.LIMIT:
        why = f"It is not sure that it matters. {why}"
    # If all is clear, the end of the page says how to repair it, only once.
    to_do = "" if all_clear else words.to_do
    if function:
        # These two are only our words, and never those of the file.
        why, to_do = (
            text.replace("The script", function).replace("the script", function)
            for text in (why, words.to_do)
        )
        if finding.kind is Kind.NAME and (found := _RENAMED.match(finding.text)):
            # With the new name only, it would not read the files of before.
            to_do = (
                "If it is the same data, add this after reading the file: "
                f'df = df.rename(columns={{"{found[2]}": "{found[1]}"}})'
            )
    return Note(_name_finding(finding), where=where, why=why, to_do=to_do)


def _name_finding(finding: Finding) -> str:
    """Return the text without the advice, which has its own line."""
    text = finding.text.removesuffix(" Check that it is the same data.")
    return text.removesuffix(".")


def _explain_earlier(run: Run) -> list[Part]:
    parts = []
    if run.earlier:
        lines = (
            f"Review their tables in {_shorten(run.folder)}/forms",
            f"Start with {run.first_earlier}: the others are compared with it.",
        )
        title = f"{count(run.earlier, 'file')} of before read well"
        parts.append(Part(title, lines))
    if run.left_out:
        lines = tuple(f"{name}: {why}" for name, why in run.left_out)
        parts.append(Part("Files of before that were not kept", lines))
    return parts


def _explain_guesses(run: Run) -> Part:
    is_done = run.outcome is Outcome.REPAIRED
    lines = []
    for guess in run.guesses:
        lines.append(
            f'"{guess.before}" (column {guess.before_letter}) '
            f"{'is' if is_done else 'may be'} now "
            f'"{guess.after}" (column {guess.after_letter})'
        )
        if guess.same_name_letter and not is_done:
            column = guess.same_name_letter
            lines.append(f"Careful: the name of before is now in column {column}.")
    title = "You confirmed that it is the same data" if is_done else ""
    return Part(title or "Is it the same data?", tuple(lines), style="bold yellow")


def _tell_what_to_do(run: Run, script: str) -> tuple[str, ...]:
    if run.outcome is Outcome.FIRST:
        return ("Review this table: the next files are compared with this one.",)
    if run.outcome is Outcome.WITH_DOUBTS:
        return ("The next files are not compared with this one.",)
    if run.outcome is Outcome.REPAIRED:
        changed, forms = run.changed
        return (
            f"{changed} now reads this file and also those of before.",
            f"Keep {forms} next to it: it has the names of each file.",
            f"To go back to the script of before: drm undo {changed}",
        )
    if run.outcome is not Outcome.STOPPED:
        return ()
    lines = []
    if run.repair_problem:
        lines.append(f"It was not repaired. {run.repair_problem}")
    elif run.can_be_repaired:
        lines.append("To repair the script: use the same command with --fix")
    if run.guesses:
        lines.append(f"If it is the same data: drm confirm {script}")
    lines.append("To repair it by hand: correct the script and use the same command")
    if run.has_table and not any(example.error for example in run.broken):
        table = f"{_shorten(run.folder)}/pending/table.csv"
        lines.append(f"If the new table is right: drm accept {script}")
        lines.append(f"The new table, to review it: {table}")
    return tuple(lines)


def _tell_what_to_do_in_python(run: Run, function: str) -> tuple[str, ...]:
    if run.outcome is Outcome.FIRST:
        return ("Review this table: the next files are compared with this one.",)
    if run.outcome is Outcome.WITH_DOUBTS:
        return ("The next files are not compared with this one.",)
    if run.outcome is not Outcome.STOPPED:
        return ()
    lines = [f"Correct {function} so that it reads this file and also those of before."]
    if run.guesses or run.can_be_repaired:
        lines.append(
            "driftmend can also repair it, if you save it in a .py file with a "
            "function called transform."
        )
    if run.has_table and not any(example.error for example in run.broken):
        table = f"{_shorten(run.folder)}/pending/table.csv"
        lines.append("If the new table is right, use .accept() on this result.")
        lines.append(f"The new table, to review it: {table}")
    return tuple(lines)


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
