# Guide

The detail of each command. To start, see the [README](../README.md#use-it-with-your-script-in-the-terminal).

- [`compare`](compare.md): which files of a report changed their form, and what changed.
- [`check`](check.md): if what changed affects your script, and in which line.
- [`run`](run.md): get the table only if it can be trusted. Also `--fix`, `confirm`, `accept`, `undo`, `history` and `show`.
- [In your ETL or in a notebook](python.md): the same as `run`, from Python, and which format your code needs.
- [`inspect`](inspect.md): what an Excel file contains, and what could lead to wrong data.

`check` and `run` execute your script, so they need pandas and everything else that it uses. `compare` and `inspect` work without pandas.

`inspect`, `compare`, `check`, `run`, `accept`, `confirm`, `undo` and `show` have `--ai`, which prints plain text with exact values, and `--json`. No command waits for an answer while it runs.

## Exit codes

| Command | 0 | 1 | 2 |
|---|---|---|---|
| `compare` | the same form | something changed | a file could not be compared |
| `check` | the script is not affected | it is affected | it is not sure, or the command is wrong |
| `run` | the table was delivered | it stopped: the table would be wrong | it stopped: it is not sure, or the command is wrong |

## Earlier versions

driftmend used to turn an Excel file into tables with a recipe, using the command `convert` and another `check`. They are not part of it any more. The last version with them is in the tag [`recipes-final`](https://github.com/luis-cieza-silva/driftmend/tree/recipes-final).
