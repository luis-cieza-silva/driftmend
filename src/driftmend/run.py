"""Deliver the table of a script only if it can be trusted, and leave a record of why.

It joins `check` with what is kept in the state: the last good file of each form, to
know what changed, and an example of each one, to know if the script still reads it.
"""

import csv
import hashlib
import io
import math
import time
from dataclasses import asdict, replace
from datetime import UTC, datetime
from itertools import zip_longest
from pathlib import Path

from driftmend.check import (
    TIMEOUT,
    Made,
    Review,
    ScriptError,
    Verdict,
    review_script,
)
from driftmend.compare import compare_files, compare_two, find_files, read_file
from driftmend.outcome import BrokenExample, LastDelivery, Outcome, Run
from driftmend.run_view import render
from driftmend.state import KnownForm, State, write_whole

# Two figures are the same if only the last digits are not, as after another sum.
_TOLERANCE = 1e-9


class StateError(Exception):
    """What was asked cannot be done. The message is meant for the user."""


def run_script(
    script: Path,
    file: Path,
    out: Path,
    *,
    accept_doubts: bool = False,
    earlier: Path | None = None,
    root: Path | None = None,
    timeout: float = TIMEOUT,
) -> Run:
    """Write the table of a file in `out`, or leave `out` as it was and say why.

    It never changes the script or the file.
    """
    _find_out_problem(out)
    state = State(script, root)
    start = time.monotonic()
    run = Run(
        state.start_run(),
        Outcome.STOPPED,
        file.name,
        str(out.resolve()),
        when=_now(),
        script_hash=_hash(script),
        folder=str(state.folder),
    )
    runner = _Runner(script, state, run.number, timeout)
    if earlier:
        runner.learn(run, earlier, file)
    runner.decide(run, file, accept_doubts)
    if run.outcome is Outcome.STOPPED and out.exists():
        run.last_delivery = _find_last_delivery(state.list_records(), run)
    run.seconds = round(time.monotonic() - start, 1)
    _save(state, run)
    return run


def accept(script: Path, *, root: Path | None = None) -> Run:
    """Deliver the table that was stopped, and take its file as a good one."""
    state = State(script, root)
    pending = state.get_pending()
    if pending is None:
        raise StateError("There is no stopped table to accept.")
    data = pending.data
    if pending.table is None:
        raise StateError(
            "The last run stopped without a table, so there is nothing to accept."
        )
    if data["script_hash"] != _hash(script):
        raise StateError(
            "The script was edited after that table was made. Use run again."
        )
    if data["has_failed_examples"]:
        raise StateError(
            "The script does not read a file of before any more. Correct it so that it "
            "reads both, or delete the folder of that form if it does not matter."
        )
    out = Path(data["out"])
    _find_out_problem(out)
    table = pending.table.read_bytes()
    number = state.start_run()
    forms = {form.number: form for form in state.list_forms()}
    for form, path in pending.examples.items():
        state.set_example(form, number, forms[form].example.file, path.read_bytes())
    form = data["form"]
    if form is None:
        form = state.add_form(number, pending.file, table)
    state.set_last(form, number, pending.file)
    run = Run(
        number,
        Outcome.ACCEPTED,
        pending.file.name,
        str(out),
        rows=_count_rows(table),
        is_new_form=data["form"] is None,
        left_out_index=tuple(data["left_out_index"]),
        has_table=True,
        when=_now(),
        script_hash=data["script_hash"],
        folder=str(state.folder),
    )
    write_whole(out, table)
    _save(state, run)
    state.clear_pending()
    return run


class _Runner:
    def __init__(self, script: Path, state: State, number: int, timeout: float):
        self._script = script
        self._state = state
        self._number = number
        self._timeout = timeout

    def decide(self, run: Run, file: Path, accept_doubts: bool) -> None:
        forms = self._state.list_forms()
        near, is_same = _find_nearest(forms, file)
        before = near.last.file if near else file
        review = self._review(before, file, forms)
        run.check = review.check
        run.compared_with = before.name if near else ""
        run.broken, others = _find_broken(forms, review.examples)
        table = review.after.table
        run.has_table = table is not None
        run.rows = _count_rows(table) if table is not None else None
        run.is_new_form = not is_same
        run.left_out_index = review.after.left_out
        is_good = review.check.verdict is Verdict.NOT_AFFECTED and not run.broken
        with_doubts = (
            accept_doubts
            and review.check.verdict is Verdict.NOT_SURE
            and not run.broken
        )
        if table is None or not (is_good or with_doubts):
            data = {
                "script_hash": run.script_hash,
                "out": run.out,
                "form": near.number if near and is_same else None,
                "left_out_index": run.left_out_index,
                "has_failed_examples": any(b.error for b in run.broken),
            }
            self._state.set_pending(file, table, others, data)
            return
        run.outcome = Outcome.DELIVERED if near else Outcome.FIRST
        if is_good:
            self._keep(file, table, near if is_same else None)
        else:
            # Nobody reviewed it, so the next files are not compared with it.
            run.outcome = Outcome.WITH_DOUBTS
        write_whole(Path(run.out), table)
        self._state.clear_pending()

    def learn(self, run: Run, folder: Path, new: Path) -> None:
        """Keep an example of each form of the files of before.

        It goes from the newest to the oldest, because the script was written for the
        newest ones. With an old one first, a wrong table would be the base.
        """
        paths = [p for p in find_files([folder]) if p.resolve() != new.resolve()]
        files = _sort(paths)
        run.left_out = [(path.name, problem) for path, problem in files if problem]
        # The file of each form to compare with: the one of the year after.
        nearest: dict[int, Path] = {}
        for path in [path for path, problem in files if not problem][::-1]:
            forms = [
                replace(form, last=replace(form.last, file=nearest[form.number]))
                if form.number in nearest
                else form
                for form in self._state.list_forms()
            ]
            near, is_same = _find_nearest(forms, path)
            review = self._review(near.last.file if near else path, path, forms)
            broken, _ = _find_broken(forms, review.examples)
            table = review.after.table
            is_good = review.check.verdict is Verdict.NOT_AFFECTED and not broken
            if table is None or not is_good:
                run.left_out.append((path.name, _explain(review)))
                continue
            run.earlier += 1
            run.first_earlier = run.first_earlier or path.name
            if is_same:
                nearest[near.number] = path
            else:
                nearest[self._keep(path, table, None)] = path

    def _review(self, before: Path, after: Path, forms: list[KnownForm]) -> Review:
        examples = [form.example.file for form in forms]
        return review_script(
            self._script, before, after, examples, timeout=self._timeout
        )

    def _keep(self, file: Path, table: bytes, form: KnownForm | None) -> int:
        number = (
            form.number if form else self._state.add_form(self._number, file, table)
        )
        self._state.set_last(number, self._number, file)
        return number


def _find_last_delivery(records: list[dict], run: Run) -> LastDelivery | None:
    """Find the last table delivered where this run had to write its own."""
    stops = 1
    for record in reversed(records):
        # A run that was cut does not say where it was going to write.
        if record["number"] >= run.number or record.get("out") != run.out:
            continue
        if record["outcome"] != Outcome.STOPPED:
            return LastDelivery(record["file"], record["when"], stops)
        stops += 1
    return None


def _find_nearest(forms: list[KnownForm], file: Path) -> tuple[KnownForm | None, bool]:
    """Return the form that is most alike, and whether the file has that same form."""
    if not forms:
        return None, False
    new = read_file(file, file.name)
    changes = []
    for form in forms:
        last = read_file(form.last.file, form.last.file.name)
        # The one that cannot be compared says why later, in the check.
        changes.append((compare_two(last, new), form))
    change, form = max(
        changes,
        key=lambda c: (not c[0].is_other_form, c[0].likeness, c[1].last.number),
    )
    return form, not change.is_other_form


def _find_broken(
    forms: list[KnownForm], made: list[Made]
) -> tuple[list[BrokenExample], dict[int, bytes]]:
    """Return the examples whose table is not the accepted one, and the new tables."""
    broken, tables = [], {}
    # If the script did not run, there are none.
    for form, result in zip(forms, made, strict=False):
        name = form.example.file.name
        if result.table is None:
            error = result.error or ScriptError("Error", "It gave no table.")
            broken.append(BrokenExample(form.number, name, error))
        elif text := find_difference(form.example.table.read_bytes(), result.table):
            broken.append(BrokenExample(form.number, name, difference=text))
            tables[form.number] = result.table
    return broken, tables


def find_difference(before: bytes, after: bytes) -> str:
    """Say the first thing that is not the same in two tables. Empty if they are."""
    some, others = _read_rows(before), _read_rows(after)
    if some[:1] != others[:1]:
        names = [set(rows[0]) if rows else set() for rows in (some, others)]
        if gone := sorted(names[0] - names[1]):
            return f'It does not have the column "{gone[0]}".'
        if new := sorted(names[1] - names[0]):
            return f'It has a new column "{new[0]}".'
        return "Its columns are in another order."
    if len(some) != len(others):
        return f"It had {len(some) - 1:,} rows, and now it has {len(others) - 1:,}."
    for number, (row, other) in enumerate(zip(some, others, strict=True)):
        # A row with one empty cell can be an empty line.
        for name, value, new in zip_longest(some[0], row, other, fillvalue=""):
            if not _is_same_value(value, new):
                return f'Row {number:,}, "{name}": it was "{value}", now it is "{new}".'
    return ""


def _is_same_value(some: str, other: str) -> bool:
    if some == other:
        return True
    try:
        return math.isclose(float(some), float(other), rel_tol=_TOLERANCE)
    except ValueError:
        return False


def _read_rows(table: bytes) -> list[list[str]]:
    return list(csv.reader(io.StringIO(table.decode(), newline="")))


def _count_rows(table: bytes) -> int:
    return max(0, len(_read_rows(table)) - 1)


def _sort(paths: list[Path]) -> list[tuple[Path, str]]:
    """Put the files in the order of `compare`, and then those it could not read."""
    by_name = {path.name: path for path in paths}
    comparison = compare_files(paths)
    return [
        (by_name[file.name], file.problem or "")
        for file in [*comparison.files, *comparison.problems]
    ]


def _explain(review: Review) -> str:
    check = review.check
    if check.problem:
        return check.problem
    if check.error:
        return f"{check.error.type}: {check.error.message}"
    if check.findings:
        return check.findings[0].text
    return "The table of another file of before is not the same."


def _save(state: State, run: Run) -> None:
    # Also as it was told, so that an old record is read as it was that day.
    state.save_record(run.number, {**asdict(run), "text": render(run)})


def _find_out_problem(out: Path) -> None:
    if out.suffix.lower() != ".csv":
        raise StateError(f'The table is saved as CSV, and "{out.name}" is not .csv.')
    if not out.resolve().parent.is_dir():
        raise StateError(f'The folder of "{out}" does not exist.')


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")
