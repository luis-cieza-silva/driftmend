# driftmend

[Español](https://github.com/luis-cieza-silva/driftmend/blob/main/README.es.md)

**Your script reads an Excel report that comes out again and again. One day the report changes, and the script fails, or gives a wrong table without an error. driftmend finds what changed, stops the wrong table, and can repair the script.**

## How it works

You already have a Python script that turns an Excel file into a table. Instead of running it directly, you run it with `drm run`. Before it gives you the table, driftmend compares the new Excel file with the last one that your script read well:

- **If your script still reads it well,** you get the table.
- **If something changed and the table would be wrong, or it is not sure,** it stops, tells you what changed and keeps your last good table.
- **If the change is clear,** it can repair your script when you ask for it.

## Example: the sales of a store

Every month the store gets an Excel file with its sales. This script takes the columns `Product` and `Total`:

```python
# transform.py
import pandas as pd


def transform(path):
    df = pd.read_excel(path, sheet_name="Sales")
    return df[["Product", "Total"]]
```

### January: the first table

This is `january.xlsx`:

| Product | Total |
|---|---|
| Coffee | 120 |
| Bread | 150 |
| … | … |

```
drm run transform.py january.xlsx --out table.csv
```

driftmend runs the script, saves the result in `table.csv` and remembers what this Excel file is like.

### February: the Excel file changed

Somebody renamed a column. It was **Product**, and in `february.xlsx` it is **Products**:

| **Products** | Total |
|---|---|
| Coffee | 135 |
| Bread | 165 |
| … | … |

The script looks for `Product`, which is not there any more. You use the same command with the new file:

```
drm run transform.py february.xlsx --out table.csv
```

driftmend stops, and `table.csv` still has the sales of January. Among other things, it says:

```
1.  "Product" is now "Products" (8 of 8 texts are the same)
    Where           line 7 of transform.py
    Why it matters  The script looks for the name of before.
```

That is: line 7 of your script uses `Product`, and that column is now called `Products`. It knows it because the names are almost equal and the eight products are the same.

### The repair

Add `--fix` to the same command:

```
drm run transform.py february.xlsx --out table.csv --fix
```

Now your script understands both names, and `table.csv` has the sales of February:

| Product | Total |
|---|---|
| Coffee | 135 |
| Bread | 165 |
| … | … |

## What to know before you use it

It works in the terminal and from Python, on your computer. It uses no AI and sends nothing anywhere. It never changes your Excel files, and it changes your script only if you ask for it.

**Status:** early development. The commands can still change.

## Install

```
pip install driftmend
```

It needs Python 3.12 or newer. Install it in the same environment as your script, with pandas and everything else that it uses. The command is `drm`, and `driftmend` does the same.

To see which version you have, use `drm --version`. To update it, use what you installed it with:

| Installed with | To update it |
|---|---|
| `pip install driftmend` | `pip install --upgrade driftmend` |
| `uv add driftmend`, in a project | `uv sync --upgrade-package driftmend` |
| `uv tool install driftmend` | `uv tool upgrade driftmend` |

## Use it with your script, in the terminal

1. **Put your code in a function `transform(path)`, in a `.py` file**, as in the example. It reads one Excel file with pandas, returns the table (a DataFrame) and does nothing else.
2. **Make the first table with a file that your script reads well, and review it.** The next files are compared with that one.
3. **Use the same command with each new file.**

If it stops, look at what it says:

| What it says | What to do |
|---|---|
| To repair the script: use the same command with --fix | Do it: the change is clear, and driftmend repairs the script |
| "Is it the same data?" | Read the names. If it is, `drm confirm transform.py` repairs the script |
| The table is right, after you reviewed it | `drm accept transform.py` delivers it |
| Anything else | Correct the script by hand, and use `run` again |

`drm undo transform.py` goes back to the script of before a repair.

## Use it in your ETL or in a notebook

Without the terminal, and with a function that has any name:

```python
import driftmend
import pandas as pd


def clean(path):
    df = pd.read_excel(path, sheet_name="Sales")
    return df[["Product", "Total"]]


result = driftmend.run(clean, file="february.xlsx", out="table.csv")

if result.ok:
    print(result.table)  # a DataFrame, ready to load in your database
else:
    print(result)  # what changed, in which line, and what to do
```

It works the same in a program and in Jupyter. **We recommend one function that takes the path, returns the table and does nothing else.** [If your code has another format, here is what to do](https://github.com/luis-cieza-silva/driftmend/blob/main/guide/python.md).

## Only look at the files

Without changing or saving anything:

```
drm check transform.py --before january.xlsx --after february.xlsx
drm compare reports/
drm inspect february.xlsx
```

`check` says if a change affects your script, `compare` says which files changed their form, and `inspect` shows what an Excel file contains. The [guide](https://github.com/luis-cieza-silva/driftmend/blob/main/guide/README.md) has the detail of each command.

## For coding agents

Add `--ai` to get plain text with exact values, or `--json` for programs. The exit code of `run` is 0 if the table was delivered, 1 if it would be wrong and 2 if it is not sure; [here](https://github.com/luis-cieza-silva/driftmend/blob/main/guide/README.md#exit-codes) are the others. You can paste this in your `AGENTS.md` or `CLAUDE.md`:

```markdown
## Excel reports
- Get the tables with `drm run <script> <file> --out <table>.csv --ai`, not by running the script alone.
- If it stops, tell the user what changed. The table was not updated.
- If it says that the change is clear, you can use `--fix`. Then show the user what changed in the script.
- If it asks "Is it the same data?", ask the user. Never use `drm confirm`, `drm accept` or `--accept-doubts` on your own.
- To see an Excel file, use `drm inspect <file> --ai`.
```

## Limits

- **It reviews the form of the file and not its values.** If "Lima" is now "LIMA", those rows can be missing without a warning.
- **It runs your script many times,** with your permissions. So `transform` must not save or send anything.
- **If you confirm two columns that are not the same data, the table is wrong,** and no test can see it.
- **It repairs only scripts that use `pd.read_excel`,** with one sheet and one line of names. [More about repairs](https://github.com/luis-cieza-silva/driftmend/blob/main/guide/run.md#repair-the-script).
- **It reads `.xlsx` and `.xls` files,** and the table is always CSV.

[Changelog](https://github.com/luis-cieza-silva/driftmend/blob/main/CHANGELOG.md) · [License: MIT](https://github.com/luis-cieza-silva/driftmend/blob/main/LICENSE)
