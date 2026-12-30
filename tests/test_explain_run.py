"""What a person reads after `check` and `run`."""

from dataclasses import replace

import pytest

from driftmend.check import Check, Finding, Guess, Kind, ScriptError, Verdict
from driftmend.explain_run import explain_check, explain_history, explain_run
from driftmend.outcome import BrokenExample, LastDelivery, Outcome, Run

from .test_human import draw

RENAMED = Finding(Kind.NAME, '"Product" is now "Products".', (6, 7), is_clear=True)
DOUBT = Finding(Kind.CONTENT, '"Store" has other texts.', is_sure=False)
ERROR = ScriptError("KeyError", "['Product'] not in index", 6)
FAILS = Check(Verdict.AFFECTED, [RENAMED], ERROR, runs=11)
STOPPED = Run(
    2,
    Outcome.STOPPED,
    "february.xlsx",
    "table.csv",
    compared_with="january.xlsx",
    check=FAILS,
    folder=".driftmend/transform.py",
    last_delivery=LastDelivery("january.xlsx", "2026-12-30T10:00:00", 1),
)


def show(page, width=100):
    text = draw(lambda screen: screen.show_page(page), width)
    return "\n".join(line.rstrip() for line in text.split("\n"))


def test_a_stop_says_what_happened_and_what_to_do():
    assert (
        show(explain_run(STOPPED))
        == """
Stopped with february.xlsx: the script fails with it
  table.csv still has the data of january.xlsx, of 2026-12-30.
  Compared with january.xlsx.

The error of the script in line 6
  KeyError: ['Product'] not in index

1 thing to review

  1.  "Product" is now "Products"
      Where           lines 6 and 7 of transform.py
      Why it matters  The script looks for the name of before.

What to do now
  To repair the script: use the same command with --fix
  To repair it by hand: correct the script and use the same command

"""
    )


def test_a_wrong_table_can_be_accepted():
    check = Check(Verdict.AFFECTED, [replace(RENAMED, is_clear=False)])
    run = replace(STOPPED, check=check, has_table=True)

    text = show(explain_run(run))

    assert "the script gives a wrong table with it" in text
    assert "--fix" not in text
    assert "What to do      If it is the same data, use the new name" in text
    assert "If the new table is right: drm accept transform.py" in text
    assert ".driftmend/transform.py/pending/table.csv" in text


def test_a_doubt_is_not_said_as_a_fact():
    check = Check(Verdict.NOT_SURE, [DOUBT, RENAMED])

    text = show(explain_run(replace(STOPPED, check=check)))

    assert "Stopped with february.xlsx: the table may be wrong" in text
    assert "2 things to review" in text
    assert text.index("Products") < text.index("Store")
    assert "It is not sure that it matters." in text


def test_the_cause_goes_before_its_effect():
    effect = Finding(Kind.TABLE, "The table has a new column.")
    check = Check(Verdict.AFFECTED, [DOUBT, effect, RENAMED])

    [part] = explain_check(check, "t.py", "a.xlsx").parts[:1]

    titles = [note.title for note in part.notes]
    assert titles == [
        '"Product" is now "Products"',
        "The table has a new column",
        '"Store" has other texts',
    ]


def test_a_question_has_its_command():
    guess = Guess("Data", "Total", "B", "Total income", "B")
    check = Check(Verdict.AFFECTED, [replace(RENAMED, is_clear=False)], ERROR)

    text = show(explain_run(replace(STOPPED, check=check, guesses=[guess])))

    assert "Is it the same data?" in text
    assert '"Total" (column B) may be now "Total income" (column B)' in text
    assert "If it is the same data: drm confirm transform.py" in text


def test_a_repair_only_says_what_changed():
    run = replace(
        STOPPED,
        outcome=Outcome.REPAIRED,
        rows=8,
        changed=["transform.py", "transform_forms.py"],
    )

    text = show(explain_run(run))

    assert "Script repaired, and table.csv is ready: 8 rows of february.xlsx" in text
    assert "What changed in february.xlsx" in text
    assert "KeyError" not in text and "to review" not in text
    assert "drm undo transform.py" in text


@pytest.mark.parametrize(
    ("outcome", "answer"),
    [
        (Outcome.FIRST, "table.csv is ready: 1 row of a.xlsx"),
        (Outcome.DELIVERED, "table.csv is ready: 1 row of a.xlsx"),
        (Outcome.WITH_DOUBTS, "table.csv is ready, with doubts"),
        (Outcome.ACCEPTED, "Accepted, and table.csv is ready"),
        (Outcome.UNDONE, "transform.py is as it was before the repair"),
    ],
)
def test_every_outcome_has_its_answer(outcome, answer):
    run = Run(1, outcome, "a.xlsx", "table.csv", rows=1, changed=["transform.py"])

    assert explain_run(run).answer.startswith(answer)


def test_what_else_a_run_can_say():
    run = replace(
        STOPPED,
        broken=[BrokenExample(1, "2020.xlsx", ERROR)],
        earlier=2,
        first_earlier="2021.xlsx",
        left_out=[("2019.xlsx", "it has no table")],
        repair_problem="It has two sheets.",
        last_delivery=LastDelivery("a.xlsx", "2026-12-30", 3),
    )

    text = show(explain_run(run))

    for part in (
        "does not read well a file of before",
        "2020.xlsx: line 6: KeyError",
        "2 files of before read well",
        "2019.xlsx: it has no table",
        "It was not repaired. It has two sheets.",
        "It stopped 3 times since then.",
    ):
        assert part in text


def test_every_kind_of_finding_is_explained():
    for kind in Kind:
        finding = Finding(kind, "Something.")
        page = explain_check(Check(Verdict.AFFECTED, [finding]), "t.py", "a.xlsx")
        [note] = page.parts[0].notes
        assert note.why and note.to_do, kind


def test_check_says_the_answer_first():
    def answer(check):
        return explain_check(check, "t.py", "a.xlsx").answer

    assert answer(Check(Verdict.NOT_AFFECTED)) == "a.xlsx does not affect t.py"
    assert answer(FAILS) == "t.py fails with a.xlsx"
    assert answer(Check(Verdict.AFFECTED, [RENAMED])) == (
        "t.py gives a wrong table with a.xlsx"
    )
    assert "a person has to look" in answer(Check(Verdict.NOT_SURE, [DOUBT]))
    page = explain_check(Check(Verdict.NOT_SURE, problem="No pandas."), "t.py", "a")
    assert "could not be checked" in page.answer
    assert "No pandas." in show(page)


def test_changes_without_effect_are_counted():
    check = Check(Verdict.NOT_AFFECTED, harmless=[f"change {n}" for n in range(11)])

    text = show(explain_check(check, "t.py", "a.xlsx"))

    assert "change 7" in text and "change 8" not in text
    assert "And 3 more." in text


def test_the_history():
    assert "no runs" in explain_history([]).answer
    record = {"number": 1, "when": "2026-12-30T10:11:12", "outcome": "stopped"}
    assert "1  2026-12-30 10:11  stopped" in explain_history([record]).lines[0]


def test_texts_of_the_file_cannot_control_the_terminal():
    finding = replace(RENAMED, text="[red]a[/red]\x1b[2J\nb")

    text = show(explain_run(replace(STOPPED, check=Check(Verdict.AFFECTED, [finding]))))

    assert "\x1b" not in text
    assert "[red]a[/red]\\x1b[2J b" in text
