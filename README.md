# driftmend

[Español](https://github.com/luis-cieza-silva/driftmend/blob/main/README.es.md)

**Your script reads an Excel report that comes out again and again. One day the report changes, and the script fails, or gives a wrong table without an error. driftmend finds what changed, stops the wrong table, and can repair the script.**

## An example

A store gets a sales report every month, and this script takes two columns of it:

```python
# transform.py
import pandas as pd


def transform(path):
    df = pd.read_excel(path, sheet_name="Sales")
    return df[["Product", "Total"]]
```

In January it works. In February somebody writes **Products** instead of **Product**, and adds a column:

`january.xlsx`

| Product | Total |
|---|---|
| Coffee | 120 |
| Bread | 150 |

`february.xlsx`

| Products | Category | Total |
|---|---|---|
| Coffee | Drinks | 135 |
| Bread | Bakery | 165 |

The script fails with February. driftmend says why, and does not touch the table of January:

```
$ drm run transform.py february.xlsx --out table.csv

Stopped with february.xlsx: the script does not read well the new file.
  table.csv is as it was before.

What affects it
  Line 7: "Product" is now "Products" (8 of 8 texts are the same).
    Clear: there is one way to repair it.
```

With `--fix`, it repairs the script and gives the table of February. The script still reads the file of January:

```
$ drm run transform.py february.xlsx --out table.csv --fix

Repaired and delivered: 8 rows of february.xlsx in table.csv.
```

The two blocks are shortened, and the files have eight products.

It works in the terminal, on your computer. It uses no AI and sends nothing anywhere. It never changes your Excel files, and it changes your script only if you ask for it.

**Status:** early development. The commands can still change.

## Install

```
pip install driftmend
```

It needs Python 3.12 or newer. Install it in the same environment as your script, with pandas and everything else that it uses. The command is `drm`, and `driftmend` does the same.

## Quick start

**1. Your script needs a function `transform(path)`** that reads one Excel file with pandas, returns a DataFrame and does nothing else, as in the example.

**2. Make the first table** with a file that the script reads well, and review it. The next files are compared with this one:

```
drm run transform.py january.xlsx --out table.csv
```

**3. Use the same command with each new file.** If the script still reads it well, you get the table. If not, it stops, says why, and `table.csv` stays as it was:

```
drm run transform.py february.xlsx --out table.csv
```

**4. If it stopped, choose what to do:**

| What it says | What to do |
|---|---|
| What changed is clear | Add `--fix` to the same command: it repairs the script |
| "Is it the same data?" | Read the names. If it is, `drm confirm transform.py` repairs the script |
| The table is right, after you reviewed it | `drm accept transform.py` delivers it |
| Anything else | Correct the script by hand, and use `run` again |

`drm undo transform.py` goes back to the script of before a repair.

**To only look,** without changing or saving anything:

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
