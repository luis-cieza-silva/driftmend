# Changelog

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Until version 1.0, the commands can change.

## [0.4.0] - 2027-01-01

- The message is one sentence with the problem, and under it where it is and the line or the command that fixes it, if it is known. It also makes sense if the same file has new data. The error of Python is only said if the cause is not known.
- `run` only says what affects your script. The other changes are in `drm check`, `--ai` and `--json`.
- When it stops, it only says that the table was not updated or not created. How old the last table is stays in `--ai` and `--json`.
- When it works, the message says if the table was created or updated, and not that it is ready. `--json` has it in `is_new_table`.
- From Python, `out` is optional. Without it, no CSV file is saved: the table is in `result.table`, to save it in any format or to load it in a database.
- The examples use `import driftmend as drm`, and the messages say `drm.run`. `import driftmend` works as before.

## [0.3.0] - 2026-12-31

- When `run` or `check` stop, the message says what changed, where your code uses it and how to fix it, in that order. The error of Python goes at the end. `--ai` and `--json` do not change (#203).
- The code, the paths and the commands of the message are never cut, so they can be copied. The line to rename a column also has the spaces that nobody sees.
- It says that a table was not created if it did not exist, and that you have to review the new one if it can be right.
- From Python, `print(result)` says to use `fix=True` and `.accept()`, and not the options of the terminal.
- The README is a short quickstart, with drawings and code that runs as it is pasted. The rules for AI agents and how to update are in the guide (#202).

## [0.2.0] - 2026-12-30

- `run` also asks if it is the same data when a column has a longer name and moved to another place, such as "Product" in A and "Product name" in B. Before, it only said that the column was gone (#184).
- `check` and `run` say once that a column has another name when the script reads it by its place, and not four times. `drm confirm`, or `--fix` if the change is clear, keeps the name of before in the table (#191).
- `show` prints the same clear view as `run`. The earlier text is in the new `show --ai` (#188).
- **From Python:** `driftmend.run(clean, file="new.xlsx", out="table.csv")` works with any function, also in Jupyter. `result.ok`, `result.table` and `print(result)` say what happened. The new page of the guide says which format the code needs (#195).
- The internal module `driftmend.run` is now `driftmend.delivery`. If you imported `run_script` from it, use `driftmend.run`.
- `drm --version` and `driftmend.__version__` say which version is installed. The README says how to update it (#198).

## [0.1.1] - 2026-12-30

- `inspect` explains each thing to review: an example of the file, where it is, why it matters and what to do. It says once what repeats in many sheets, joins the sheets with the same layout, and always shows some data as an example. `--ai` and `--json` do not change.
- `compare`, `check` and `run` do the same: first the answer, then each thing to review, with the line of the script, why it matters and what to do. `compare` says once what changed in the same way in several sheets, and shows at most five lines of each list; `--ai` has all of them.

## [0.1.0] - 2026-12-30

First version on PyPI. The command is `drm`, and also `driftmend`.

- `compare`: says which files of a report changed their form, and what changed.
- `check`: says if a change affects a script that reads the file with pandas, and in which line. It also finds the changes that give a wrong table without an error.
- `run`: delivers the table of a script only if it can be trusted. If not, it stops, keeps the earlier table and says how old it is. With `accept`, `history` and `show`.
- `run --fix`: repairs the script if what changed is clear, and tests the repair before it changes the script. The script still reads the files of before.
- `confirm`: repairs it when it is not sure that two columns are the same data, after a person says so.
- `undo`: puts back the script of before a repair.
- `inspect`: shows what an Excel file contains, and warns about what could lead to wrong data.

It reads `.xlsx` and `.xls` files.
