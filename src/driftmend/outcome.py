"""What happened in a run."""

from dataclasses import dataclass, field
from enum import StrEnum

from driftmend.check import Check, Guess, ScriptError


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
