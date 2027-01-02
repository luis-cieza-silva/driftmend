"""What happened in a run."""

from dataclasses import dataclass, field
from enum import StrEnum

from driftmend.check import Check, Finding, Guess, Kind, ScriptError, Verdict


class Outcome(StrEnum):
    # The first table of a script. Somebody has to review it.
    FIRST = "first table"
    DELIVERED = "delivered"
    # Delivered with doubts, because the user asked for it.
    WITH_DOUBTS = "delivered with doubts"
    STOPPED = "stopped"
    ACCEPTED = "accepted"
    # The script was repaired, and its table is delivered.
    REPAIRED = "repaired"
    # The script is again as it was before a repair. No table is delivered.
    UNDONE = "repair undone"


@dataclass(frozen=True, slots=True)
class BrokenExample:
    """A file of before that the script does not read any more as it did."""

    form: int
    file: str
    # How it stops. If not, what is not the same in its table.
    error: ScriptError | None = None
    difference: str = ""


@dataclass(frozen=True, slots=True)
class LastDelivery:
    """The last table that was delivered in the same file, before the run stopped."""

    file: str
    when: str
    # How many runs stopped since then, with this one.
    stops: int


@dataclass(slots=True)
class Run:
    number: int
    outcome: Outcome
    file: str
    # Where the table is saved. Empty if it is only given to the program.
    out: str
    # What it was compared with. Empty if it is the first one.
    compared_with: str = ""
    check: Check | None = None
    broken: list[BrokenExample] = field(default_factory=list)
    # The files of before that were not kept, with the reason.
    left_out: list[tuple[str, str]] = field(default_factory=list)
    # How many files of before were read well.
    earlier: int = 0
    rows: int | None = None
    is_new_form: bool = False
    # There was no table in `out` before this run.
    is_new_table: bool = False
    # To know that the table a program uses is the one that was checked.
    table_hash: str = ""
    # The first values of the numbers of the rows, which are not in the table.
    left_out_index: tuple[int, ...] = ()
    # The newest of the files of before. The others were compared with it.
    first_earlier: str = ""
    # Where the tables are that somebody can review.
    folder: str = ""
    has_table: bool = False
    # Only if the run stopped and that table is still there.
    last_delivery: LastDelivery | None = None
    # The files that a repair wrote or that were put back, first the script.
    changed: list[str] = field(default_factory=list)
    # Why the script was not repaired, if that was asked for.
    repair_problem: str = ""
    # What a person can confirm if the run stopped, or confirmed if it was repaired.
    guesses: list[Guess] = field(default_factory=list)
    seconds: float = 0
    when: str = ""
    script_hash: str = ""

    @property
    def can_be_repaired(self) -> bool:
        """Tell whether it is worth trying: all that changed is clear."""
        return bool(self.check and self.check.is_clear and not self.broken)

    @property
    def is_delivered(self) -> bool:
        return self.outcome is not Outcome.STOPPED


def read_record(record: dict) -> Run | None:
    """Return the run of a record. None if another version wrote it in another way."""
    try:
        data = {key: value for key, value in record.items() if key != "text"}
        if check := data.get("check"):
            findings = [
                Finding(**{**f, "kind": Kind(f["kind"]), "lines": tuple(f["lines"])})
                for f in check["findings"]
            ]
            data["check"] = Check(
                **{
                    **check,
                    "verdict": Verdict(check["verdict"]),
                    "findings": findings,
                    "error": _read_error(check["error"]),
                }
            )
        data["broken"] = [
            BrokenExample(**{**b, "error": _read_error(b["error"])})
            for b in data["broken"]
        ]
        if last := data.get("last_delivery"):
            data["last_delivery"] = LastDelivery(**last)
        data["left_out"] = [tuple(item) for item in data["left_out"]]
        data["left_out_index"] = tuple(data["left_out_index"])
        data["guesses"] = [Guess(**guess) for guess in data["guesses"]]
        return Run(**{**data, "outcome": Outcome(data["outcome"])})
    except (KeyError, TypeError, ValueError):
        return None


def _read_error(data: dict | None) -> ScriptError | None:
    return ScriptError(**data) if data else None
